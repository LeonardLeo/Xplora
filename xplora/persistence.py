"""Versioned, validated JSON persistence for fitted preprocessing plans.

The full plan may contain sensitive category labels and learned statistics.
JSON loading never executes code; it is not an authenticity guarantee.
"""
import json
import math
from pathlib import Path
from .preprocessing import NumericPreprocessor, NumericRule
from .mixed import MixedPreprocessor, CategoryRule

MAX_BYTES = 8_000_000
MAX_FEATURES = 1000
MAX_LEVELS = 1000


def _keys(obj, expected):
    if not isinstance(obj, dict) or set(obj) != set(expected):
        raise ValueError("Invalid plan object fields")


def _name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Invalid feature name")
    return value


def _target(value):
    return None if value is None else _name(value)


def _finite(value):
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        raise ValueError("Numeric parameters must be finite numbers")
    try:
        number = float(value)
    except (OverflowError, ValueError) as exc:
        raise ValueError("Numeric parameter exceeds supported range") from exc
    if not math.isfinite(number):
        raise ValueError("Numeric parameters must be finite numbers")
    return number


def _unique(names, target):
    if not names or len(names) > MAX_FEATURES or len(set(names)) != len(names):
        raise ValueError("Invalid feature count or duplicate features")
    if target in names:
        raise ValueError("Target cannot be a feature")


def _numeric(obj):
    _keys(obj, ("excluded_target", "features"))
    target = _target(obj["excluded_target"])
    rows = obj["features"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_FEATURES:
        raise ValueError("Invalid numeric feature count")
    rules = []
    for r in rows:
        _keys(r, ("column", "fill", "centre", "scale"))
        scale = _finite(r["scale"])
        if scale <= 0:
            raise ValueError("Scale must be positive")
        rules.append(NumericRule(_name(r["column"]), _finite(r["fill"]),
                                 _finite(r["centre"]), scale))
    _unique([r.column for r in rules], target)
    return NumericPreprocessor(tuple(rules), target)


def _mixed(obj):
    _keys(obj, ("target", "unknown", "numeric", "categories"))
    target = _target(obj["target"])
    unknown = obj["unknown"]
    if unknown not in ("indicator", "error"):
        raise ValueError("Invalid unknown-category policy")
    numeric = None if obj["numeric"] is None else _numeric(obj["numeric"])
    if numeric is not None and numeric.excluded_target != target:
        raise ValueError("Inconsistent targets")
    rows = obj["categories"]
    if not isinstance(rows, list) or len(rows) > MAX_FEATURES:
        raise ValueError("Invalid categorical feature count")
    rules = []
    for r in rows:
        _keys(r, ("column", "levels"))
        levels = r["levels"]
        if not isinstance(levels, list) or len(levels) > MAX_LEVELS:
            raise ValueError("Invalid category count")
        parsed = []
        for token in levels:
            if (not isinstance(token, list) or len(token) != 2
                    or token[0] not in ("text", "bool") or not isinstance(token[1], str)
                    or (token[0] == "bool" and token[1] not in ("true", "false"))):
                raise ValueError("Invalid category token")
            parsed.append(tuple(token))
        if parsed != sorted(set(parsed)):
            raise ValueError("Category tokens must be unique and ordered")
        rules.append(CategoryRule(_name(r["column"]), tuple(parsed)))
    names = ([r.column for r in numeric.rules] if numeric else []) + [r.column for r in rules]
    _unique(names, target)
    return MixedPreprocessor(numeric, tuple(rules), unknown, target)


def _decode(obj):
    _keys(obj, ("format", "version", "kind", "plan"))
    if obj["format"] != "xplora-preprocessor" or type(obj["version"]) is not int or obj["version"] != 1:
        raise ValueError("Unsupported preprocessing format or version")
    if obj["kind"] == "numeric":
        return _numeric(obj["plan"])
    if obj["kind"] == "mixed":
        return _mixed(obj["plan"])
    raise ValueError("Unknown preprocessing plan type")


def save_plan(plan, path, *, include_sensitive=False):
    """Save a complete fitted plan. Opt-in required for all learned parameters."""
    if include_sensitive is not True:
        raise ValueError("Set include_sensitive=True to export learned parameters")
    if isinstance(plan, NumericPreprocessor):
        obj = {"kind": "numeric", "plan": plan.parameters()}
    elif isinstance(plan, MixedPreprocessor):
        obj = {"kind": "mixed", "plan": {"target": plan.target, "unknown": plan.unknown,
               "numeric": plan.numeric.parameters() if plan.numeric else None,
               "categories": [{"column": r.column, "levels": [list(v) for v in r.levels]}
                              for r in plan.categories]}}
    else:
        raise TypeError("Expected a fitted Xplora preprocessing plan")
    obj.update(format="xplora-preprocessor", version=1)
    _decode(obj)  # Check constructed plans as well as externally supplied ones.
    payload = (json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2)+"\n").encode("utf-8")
    if len(payload) > MAX_BYTES:
        raise ValueError("Plan exceeds size budget")
    with Path(path).open("xb") as stream:
        stream.write(payload)


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key] = value
    return result


def _constant(value):
    raise ValueError("Nonfinite JSON constant")


def load_plan(path):
    with Path(path).open("rb") as stream:
        payload = stream.read(MAX_BYTES+1)
    if len(payload) > MAX_BYTES:
        raise ValueError("Plan exceeds size budget")
    try:
        obj = json.loads(payload, object_pairs_hook=_object, parse_constant=_constant)
    except (UnicodeError, RecursionError) as exc:
        raise ValueError("Invalid plan encoding or nesting") from exc
    return _decode(obj)
