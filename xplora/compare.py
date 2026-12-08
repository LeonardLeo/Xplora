"""Compare schema, missingness and observed numeric/categorical distributions."""
import numpy as np
from scipy.stats import ks_2samp, wasserstein_distance
from ._frame import check_frame, numeric


def _distribution(a, b, max_levels):
    if numeric(a) and numeric(b):
        x, y = (s.to_numpy(dtype=float, na_value=np.nan) for s in (a, b))
        x, y = x[np.isfinite(x)], y[np.isfinite(y)]
        if not len(x) or not len(y):
            return {"status": "insufficient_finite_values"}
        # KS distance is descriptive. Do not report p-values for unverified samples.
        w = float(wasserstein_distance(x, y))
        return {"method": "numeric", "reference_count": len(x), "current_count": len(y),
                "ks_distance": float(ks_2samp(x, y).statistic),
                "wasserstein_distance": w if np.isfinite(w) else None}
    if numeric(a) != numeric(b):
        return {"status": "incompatible_types"}
    a, b = a.dropna(), b.dropna()
    if not len(a) or not len(b):
        return {"status": "insufficient_observations"}
    if a.nunique() + b.nunique() > max_levels:
        return {"status": "category_budget_exceeded"}
    p, q = a.value_counts(normalize=True), b.value_counts(normalize=True)
    p, q = p.align(q, fill_value=0)
    return {"method": "categorical", "reference_count": len(a), "current_count": len(b),
            "total_variation_distance": float(np.clip(abs(p-q).sum()/2, 0, 1))}


def compare_datasets(reference, current, *, max_rows=50_000, max_levels=100, seed=42):
    check_frame(reference)
    check_frame(current)
    if not isinstance(max_rows, int) or max_rows < 2 or not 2 <= max_levels <= 1000:
        raise ValueError("Invalid distribution limits")
    ra = reference.sample(n=max_rows, random_state=seed) if len(reference) > max_rows else reference
    rb = current.sample(n=max_rows, random_state=seed) if len(current) > max_rows else current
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
                       "missing_fraction_change": b-a if a is not None and b is not None else None,
                       "distribution": _distribution(ra[name], rb[name], max_levels)})
    return {"reference_rows": len(reference), "current_rows": len(current),
            "reference_distribution_rows": len(ra), "current_distribution_rows": len(rb),
            "added_columns": [c for c in current if c not in reference],
            "removed_columns": [c for c in reference if c not in current],
            "shared_columns": shared,
            "warning": "Distances describe observed distribution differences, not causes or statistical significance."}
