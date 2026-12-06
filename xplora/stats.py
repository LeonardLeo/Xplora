"""Statistical comparisons with explicit assumptions."""
import numpy as np
from scipy import stats


def compare_means(first, second, *, confidence=0.95):
    """Welch independent-samples t-test, difference first minus second."""
    if not 0 < confidence < 1:
        raise ValueError("Confidence must be between zero and one")
    a, b = (np.asarray(v, dtype=float) for v in (first, second))
    if a.ndim != 1 or b.ndim != 1:
        raise ValueError("Samples must be one-dimensional")
    sizes = len(a), len(b)
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    if min(len(a), len(b)) < 2:
        raise ValueError("Each sample needs at least two finite observations")
    if a.var(ddof=1) == 0 and b.var(ddof=1) == 0:
        raise ValueError("Both samples have zero variance")
    result = stats.ttest_ind(a, b, equal_var=False)
    ci = result.confidence_interval(confidence_level=confidence)
    values = [a.mean()-b.mean(), result.statistic, result.pvalue, ci.low, ci.high]
    if not np.isfinite(values).all():
        raise ValueError("Statistics cannot be estimated at this numeric scale")
    return {"method": "Welch independent-samples t-test",
            "n_first": len(a), "n_second": len(b),
            "excluded_first": sizes[0]-len(a), "excluded_second": sizes[1]-len(b),
            "mean_difference": float(values[0]), "t_statistic": float(values[1]),
            "p_value": float(values[2]), "confidence_interval": [float(ci.low), float(ci.high)],
            "confidence_level": confidence,
            "assumptions": ["Independent observations within and between samples",
                            "Mean comparison appropriate; small samples require approximately normal distributions"]}
