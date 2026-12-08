"""Evaluate explicit data contracts; never modify input data."""
from dataclasses import dataclass
import math
import pandas as pd
from ._frame import check_frame, numeric


@dataclass(frozen=True)
class ColumnRule:
    nullable: bool = True
    unique: bool = False
    kind: str | None = None
    minimum: float | None = None
    maximum: float | None = None
    allowed: tuple | None = None

    def __post_init__(self):
        if self.kind not in (None, "numeric", "text", "boolean", "datetime"):
            raise ValueError("Invalid column kind")
        for bound in (self.minimum, self.maximum):
            if bound is not None and not math.isfinite(bound):
                raise ValueError("Bounds must be finite")
        if self.minimum is not None and self.maximum is not None and self.minimum > self.maximum:
            raise ValueError("Minimum exceeds maximum")


def validate(frame, rules, *, allow_extra=True):
    check_frame(frame)
    issues = []

    def add(column, rule, count):
        if count:
            issues.append({"column": column, "rule": rule, "count": int(count)})

    for name, rule in rules.items():
        if not isinstance(rule, ColumnRule):
            raise TypeError("Rules must be ColumnRule objects")
        if name not in frame:
            add(name, "missing_column", 1)
            continue
        s = frame[name]
        present = s.dropna()
        kinds = {
            "numeric": numeric(s),
            "text": all(isinstance(v, str) for v in present),
            "boolean": pd.api.types.is_bool_dtype(s),
            "datetime": pd.api.types.is_datetime64_any_dtype(s),
        }
        if rule.kind and not kinds[rule.kind]:
            add(name, "wrong_dtype", 1)
        if not rule.nullable:
            add(name, "missing_value", s.isna().sum())
        if rule.unique:
            add(name, "repeated_nonmissing_value", present.duplicated(keep=False).sum())
        if rule.allowed is not None:
            add(name, "outside_allowed_values", (~present.isin(rule.allowed)).sum())
        if rule.minimum is not None or rule.maximum is not None:
            if not numeric(s):
                add(name, "range_requires_numeric", 1)
            else:
                add(name, "nonfinite_value", (~present.map(math.isfinite).astype(bool)).sum())
                if rule.minimum is not None:
                    add(name, "below_minimum", (present < rule.minimum).sum())
                if rule.maximum is not None:
                    add(name, "above_maximum", (present > rule.maximum).sum())
    if not allow_extra:
        for name in frame.columns:
            if name not in rules:
                add(name, "unexpected_column", 1)
    return {"valid": not issues, "rows_checked": len(frame), "issues": issues}
