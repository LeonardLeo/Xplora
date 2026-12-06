import pandas as pd


def check_frame(frame):
    if not isinstance(frame, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame")
    if not frame.columns.is_unique:
        raise ValueError("Column names must be unique")
    if any(not isinstance(c, str) or not c.strip() for c in frame.columns):
        raise ValueError("Column names must be nonempty strings")
    for name, series in frame.items():
        if series.dtype == object and any(
            not pd.api.types.is_scalar(v) for v in series
        ):
            raise ValueError(f"Nested values are not supported in {name!r}")
    return frame


def numeric(series):
    return (pd.api.types.is_numeric_dtype(series)
            and not pd.api.types.is_bool_dtype(series)
            and not pd.api.types.is_complex_dtype(series))
