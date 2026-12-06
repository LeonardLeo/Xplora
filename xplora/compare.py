"""Describe schema and missingness changes between datasets."""
from ._frame import check_frame


def compare_datasets(reference, current):
    check_frame(reference)
    check_frame(current)
    shared = []
    for name in reference.columns:
        if name not in current:
            continue
        a = float(reference[name].isna().mean()) if len(reference) else None
        b = float(current[name].isna().mean()) if len(current) else None
        shared.append({"column": name,
                       "reference_dtype": str(reference[name].dtype),
                       "current_dtype": str(current[name].dtype),
                       "dtype_changed": bool(reference[name].dtype != current[name].dtype),
                       "reference_missing_fraction": a, "current_missing_fraction": b,
                       "missing_fraction_change": b-a if a is not None and b is not None else None})
    return {"reference_rows": len(reference), "current_rows": len(current),
            "added_columns": [c for c in current if c not in reference],
            "removed_columns": [c for c in reference if c not in current],
            "shared_columns": shared}
