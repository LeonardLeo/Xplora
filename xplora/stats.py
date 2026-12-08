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



def compare_proportions(first_successes, first_total, second_successes, second_total,
                        *, confidence=0.95):
    """Independent binary outcomes: difference first minus second, Newcombe-Wilson CI."""
    from math import sqrt
    from numbers import Integral

    if not 0 < confidence < 1:
        raise ValueError("Confidence must be between zero and one")
    for successes, total in ((first_successes, first_total), (second_successes, second_total)):
        if (isinstance(successes, bool) or isinstance(total, bool)
                or not isinstance(successes, Integral) or not isinstance(total, Integral)
                or total <= 0 or not 0 <= successes <= total):
            raise ValueError("Supply integer successes between zero and the positive total")
    a, b = first_successes/first_total, second_successes/second_total
    z = float(stats.norm.ppf((1 + confidence)/2))
    if not np.isfinite(z):
        raise ValueError("Confidence is too close to one for floating-point precision")

    def wilson(p, n):
        denominator = 1 + z*z/n
        centre = (p + z*z/(2*n))/denominator
        radius = z*sqrt(p*(1-p)/n + z*z/(4*n*n))/denominator
        return max(0., centre-radius), min(1., centre+radius)

    al, au = wilson(a, first_total)
    bl, bu = wilson(b, second_total)
    d = a-b
    return {
        "method": "Newcombe-Wilson independent-proportions interval",
        "first_proportion": a, "second_proportion": b, "difference": d,
        "confidence_interval": [max(-1., d-sqrt((a-al)**2+(bu-b)**2)),
                                min(1., d+sqrt((au-a)**2+(b-bl)**2))],
        "confidence_level": confidence,
        "assumptions": ["Independent Bernoulli observations within and between groups",
                        "Each unit contributes exactly one binary outcome"],
        "warning": "Do not treat repeated events, impressions or clustered observations as independent units.",
    }


def adjust_pvalues(pvalues, *, method="holm"):
    """Control family-wise error (Holm) or FDR (Benjamini-Hochberg)."""
    p = np.asarray(pvalues, dtype=float)
    if p.ndim != 1 or not np.isfinite(p).all() or ((p < 0) | (p > 1)).any():
        raise ValueError("P-values must be a one-dimensional sequence in [0, 1]")
    if method not in ("holm", "benjamini-hochberg"):
        raise ValueError("Unsupported correction")
    n = len(p)
    if not n:
        return []
    order = np.argsort(p, kind="stable")
    ranks = np.arange(1, n+1)
    if method == "holm":
        corrected = np.maximum.accumulate(p[order]*(n-ranks+1))
    else:
        corrected = np.minimum.accumulate((p[order]*n/ranks)[::-1])[::-1]
    result = np.empty(n)
    result[order] = np.clip(corrected, 0, 1)
    return result.tolist()



def compare_paired(first, second, *, confidence=.95):
    """Paired t-test on finite matched observations, difference first minus second."""
    if not 0 < confidence < 1:
        raise ValueError("Confidence must be between zero and one")
    a, b = (np.asarray(v, dtype=float) for v in (first, second))
    if a.ndim != 1 or b.ndim != 1 or a.shape != b.shape:
        raise ValueError("Supply equally sized one-dimensional paired samples")
    keep = np.isfinite(a) & np.isfinite(b)
    with np.errstate(over="ignore", invalid="ignore"):
        differences = a[keep]-b[keep]
    if len(differences) < 2 or not np.isfinite(differences).all():
        raise ValueError("At least two finite differences are required")
    if np.var(differences, ddof=1) == 0:
        raise ValueError("Paired differences have zero variance")
    result = stats.ttest_1samp(differences, popmean=0)
    ci = result.confidence_interval(confidence_level=confidence)
    values = [differences.mean(), result.statistic, result.pvalue, ci.low, ci.high]
    if not np.isfinite(values).all():
        raise ValueError("Statistics cannot be estimated at this numeric scale")
    return {"method": "Paired t-test", "pairs": len(differences),
            "excluded_pairs": int((~keep).sum()), "mean_difference": float(values[0]),
            "t_statistic": float(values[1]), "p_value": float(values[2]),
            "confidence_interval": [float(ci.low), float(ci.high)], "confidence_level": confidence,
            "assumptions": ["Matched observations must refer to the same units",
                            "Pairs are independent; small samples require approximately normal differences"]}


def compare_ranks(first, second):
    """Mann-Whitney U with probability-of-superiority effect, tie corrected."""
    a, b = (np.asarray(v, dtype=float) for v in (first, second))
    if a.ndim != 1 or b.ndim != 1:
        raise ValueError("Samples must be one-dimensional")
    sizes = len(a), len(b)
    a, b = a[np.isfinite(a)], b[np.isfinite(b)]
    if min(len(a), len(b)) < 2:
        raise ValueError("Each sample needs at least two finite values")
    # All pooled values equal: U is exactly half the cross-pairs, while the
    # asymptotic variance is zero. Report the degenerate case explicitly.
    all_tied = bool(np.all(a == a[0]) and np.all(b == a[0]))
    if all_tied:
        statistic, p_value, effect = len(a)*len(b)/2., None, .5
    else:
        result = stats.mannwhitneyu(a, b, alternative="two-sided", method="asymptotic")
        statistic = float(result.statistic)
        p_value = float(result.pvalue)
        effect = statistic/(len(a)*len(b))
        if not np.isfinite(p_value):
            raise ValueError("Rank comparison is undefined")
    return {"method": "Mann-Whitney U (asymptotic, tie corrected)",
            "n_first": len(a), "n_second": len(b),
            "excluded_first": sizes[0]-len(a), "excluded_second": sizes[1]-len(b),
            "u_statistic": statistic, "p_value": p_value, "all_tied": all_tied,
            "probability_of_superiority": effect, "rank_biserial": 2*effect-1,
            "assumptions": ["Independent observations within and between samples",
                            "Asymptotic p-values may be unreliable for very small samples"],
            "warning": "Tests distributional differences; it is not generally a test of equal medians. Effect counts ties as one half."}
