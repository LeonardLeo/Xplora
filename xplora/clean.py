"""Apply explicit transformations and return a separate dataset."""
from dataclasses import dataclass
import pandas as pd
from ._frame import check_frame


@dataclass
class CleaningResult:
    data: pd.DataFrame
    audit: list


def clean(frame, *, drop_duplicates=False, drop_empty_rows=False,
          drop_empty_columns=False, fill=None, strip_text=()):
    check_frame(frame)
    result = frame.copy(deep=True)
    audit = []

    def record(operation, before, **details):
        audit.append({"operation": operation, "before_shape": list(before),
                      "after_shape": list(result.shape), **details})

    for name in strip_text:
        if name not in result:
            raise KeyError(name)
        if not result[name].dropna().map(lambda v: isinstance(v, str)).all():
            raise TypeError(f"Column {name!r} contains non-string values")
        before = result.shape
        result[name] = result[name].map(lambda v: v.strip() if isinstance(v, str) else v)
        record("strip_text", before, column=name)
    for name, value in (fill or {}).items():
        if name not in result:
            raise KeyError(name)
        if not pd.api.types.is_scalar(value) or pd.isna(value):
            raise ValueError("Fill values must be non-missing scalars")
        before = result.shape
        missing = int(result[name].isna().sum())
        result[name] = result[name].fillna(value)
        record("fill", before, column=name,
               filled_cells=missing - int(result[name].isna().sum()))
    if drop_empty_rows:
        before = result.shape
        result = result.dropna(axis=0, how="all")
        record("drop_empty_rows", before)
    if drop_empty_columns:
        before = result.shape
        result = result.dropna(axis=1, how="all")
        record("drop_empty_columns", before)
    if drop_duplicates and len(result.columns):
        before = result.shape
        result = result.drop_duplicates()
        record("drop_duplicates", before)
    return CleaningResult(result, audit)
