"""Held-out prediction diagnostics, without fitting or assuming causal effects."""
import numpy as np


def regression_diagnostics(observed, predicted, *, baseline=None):
    a, b = (np.asarray(v, dtype=float) for v in (observed, predicted))
    if a.ndim != 1 or b.ndim != 1 or a.shape != b.shape:
        raise ValueError("Supply equally sized one-dimensional observed and predicted arrays")
    mask = np.isfinite(a) & np.isfinite(b)
    if baseline is not None:
        ref = np.asarray(baseline, dtype=float)
        if ref.shape != a.shape:
            raise ValueError("Baseline must match observed shape")
        mask &= np.isfinite(ref)
    if not mask.any():
        raise ValueError("No finite matched observations")
    y, p = a[mask], b[mask]
    magnitude = max(float(np.max(np.abs(y))), float(np.max(np.abs(p))))
    if baseline is not None:
        magnitude = max(magnitude, float(np.max(np.abs(ref[mask]))))
    magnitude = magnitude or 1.
    y, p = y/magnitude, p/magnitude
    e = p-y
    mse = float(np.mean(e*e))
    variance = float(np.mean((y-y.mean())**2))
    def finite(value):
        return float(value) if np.isfinite(value) else None
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        result = {"evaluated_rows": len(y), "excluded_rows": int((~mask).sum()),
                  "mae": finite(np.mean(np.abs(e))*magnitude),
                  "rmse": finite(np.sqrt(mse)*magnitude),
                  "mean_signed_error": finite(np.mean(e)*magnitude),
                  "median_absolute_error": finite(np.median(np.abs(e))*magnitude),
                  "r2": finite(1-mse/variance) if variance > 0 and len(y)>1 else None,
                  "underprediction_fraction": float((e<0).mean()),
                  "overprediction_fraction": float((e>0).mean()),
                  "warning": "Prediction minus observation defines signed error. Metrics are descriptive; use an untouched evaluation partition."}
        if baseline is not None:
            base = ref[mask]/magnitude-y
            base_mse = float(np.mean(base*base))
            result["baseline_rmse"] = finite(np.sqrt(base_mse)*magnitude)
            result["relative_mse_improvement"] = finite(1-mse/base_mse) if base_mse>0 else None
    return result
