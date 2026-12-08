"""Explicit, deterministic numeric feature expressions."""
from dataclasses import dataclass
import numpy as np
import pandas as pd
from ._frame import check_frame, numeric


@dataclass(frozen=True)
class Feature:
    name: str
    operation: str
    columns: tuple[str, ...]


def derive_features(frame, features, *, target=None, max_output_cells=20_000_000):
    """Return derived columns only, in requested order, with invalid results counted.

    No learned parameters; apply the same expressions after splitting.
    Undefined or nonfinite results become NaN, never arbitrary zero.
    """
    check_frame(frame)
    features = tuple(features)
    if isinstance(max_output_cells, bool) or not isinstance(max_output_cells, int) or max_output_cells < 1:
        raise ValueError("max_output_cells must be positive")
    if len(frame)*len(features) > max_output_cells:
        raise ValueError("Output cell budget exceeded")
    result, audit = {}, []
    arity = {"difference": 2, "ratio": 2, "product": 2, "log1p": 1, "sum": 2, "absolute": 1, "sqrt": 1, "square": 1}
    for rule in features:
        if not isinstance(rule, Feature):
            raise TypeError("Expected Feature objects")
        if not isinstance(rule.name, str) or not rule.name.strip() or rule.name in result or rule.name in frame:
            raise ValueError("Derived names must be unique, nonempty and not existing columns")
        if rule.name == target or target in rule.columns:
            raise ValueError("Cannot derive a feature from the declared target")
        if rule.operation not in arity or len(rule.columns) != arity[rule.operation]:
            raise ValueError("Unsupported operation or incorrect operand count")
        operands = []
        for name in rule.columns:
            if name not in frame or not numeric(frame[name]):
                raise ValueError(f"Expected numeric operand: {name}")
            x = frame[name].to_numpy(dtype=float, na_value=np.nan, copy=True)
            x[~np.isfinite(x)] = np.nan
            operands.append(x)
        a = operands[0]
        with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
            if rule.operation == "ratio":
                value = np.divide(a, operands[1])
            elif rule.operation == "difference":
                value = a - operands[1]
            elif rule.operation == "product":
                value = a * operands[1]
            elif rule.operation == "sum":
                value = a + operands[1]
            elif rule.operation == "absolute":
                value = np.abs(a)
            elif rule.operation == "sqrt":
                value = np.sqrt(a)
            elif rule.operation == "square":
                value = np.square(a)
            else:
                value = np.log1p(a)
        invalid = ~np.isfinite(value)
        value[invalid] = np.nan
        result[rule.name] = value
        audit.append({"name": rule.name, "operation": rule.operation, "columns": list(rule.columns),
                      "undefined_or_missing": int(invalid.sum())})
    return pd.DataFrame(result, index=frame.index.copy()), audit
