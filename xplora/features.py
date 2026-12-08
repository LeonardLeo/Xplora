"""Screen numeric redundancy and potential target leakage without selecting features."""
import numpy as np
import pandas as pd
from ._frame import check_frame, numeric


def inspect_features(frame, *, target=None, threshold=.95, max_columns=50, max_rows=50_000, seed=42):
    check_frame(frame)
    if target is not None and target not in frame:
        raise ValueError("Target column not found")
    if (not 0 < threshold <= 1 or not isinstance(max_columns, int)
            or not 2 <= max_columns <= 200 or not isinstance(max_rows, int) or max_rows < 3):
        raise ValueError("Invalid diagnostic limits")
    sample = frame.sample(n=max_rows, random_state=seed) if len(frame) > max_rows else frame
    fields = [c for c in frame if c != target and numeric(frame[c])]
    selected = fields[:max_columns]
    values = sample[selected].astype(float).replace([np.inf, -np.inf], np.nan)
    matrix = values.corr(min_periods=3)
    pairs = []
    for i, a in enumerate(selected):
        for b in selected[i+1:]:
            coefficient = matrix.loc[a, b]
            if pd.notna(coefficient) and abs(coefficient) >= threshold:
                pairs.append({"left": a, "right": b, "pearson": float(coefficient),
                              "paired_rows": int(values[[a, b]].dropna().shape[0])})
    duplicate_target = []
    if target is not None:
        for name in [c for c in frame if c != target][:max_columns]:
            left, right = sample[name], sample[target]
            observed = left.notna() & right.notna()
            count = int(observed.sum())
            if count >= 3 and right[observed].nunique() > 1:
                matches = sum(a == b for a, b in zip(left[observed], right[observed]))
                if matches == count:
                    duplicate_target.append({"column": name, "paired_rows": count,
                                             "coverage": count / len(sample)})
    # VIF is estimated on a common complete-case subset, using centred,
    # scaled columns and least squares. Singular designs are disclosed.
    vif = []
    complete = values.dropna()
    eligible = [c for c in selected if complete[c].nunique() > 1]
    if len(eligible) > 1 and len(complete) > len(eligible):
        x = complete[eligible].to_numpy(dtype=float)
        scale = np.max(np.abs(x), axis=0)
        x = x / scale
        x -= x.mean(axis=0)
        x /= x.std(axis=0)
        correlation = (x.T @ x) / len(x)
        eigenvalues, eigenvectors = np.linalg.eigh(correlation)
        singular = eigenvalues <= max(1e-12, float(eigenvalues[-1])*1e-12)
        stable = ~singular
        diagonal = np.sum(eigenvectors[:, stable]**2 / eigenvalues[stable], axis=1)
        null_weight = np.sum(eigenvectors[:, singular]**2, axis=1)
        for i, name in enumerate(eligible):
            flagged = bool(null_weight[i] > 1e-9)
            vif.append({"column": name, "vif": None if flagged else float(max(1., diagonal[i])),
                        "singular_or_near_singular": flagged})
    return {"numeric_columns": selected, "omitted_numeric_columns": len(fields)-len(selected),
            "rows_examined": len(sample), "total_rows": len(frame), "threshold": threshold,
            "correlated_pairs": pairs, "target_copy_candidates": duplicate_target,
            "vif": vif, "vif_complete_rows": len(complete),
            "warning": "Screening only. Correlation and VIF do not establish leakage; verify feature timing and availability. Null VIF indicates near singularity."}
