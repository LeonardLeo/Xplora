"""Explicit calibration and held-out evaluation of a fixed distance detector."""
from dataclasses import replace
import math
import numpy as np
import pandas as pd
from .anomaly import DistanceDetector


def calibrate_detector(detector, validation, *, alpha=.05):
    """Order-statistic calibration using a separate reference-only sample.

    Under exchangeability of finite reference scores and a future normal score,
    the strict upper-tail rule controls marginal false flags at alpha. No such
    guarantee applies under drift or nonexchangeability.
    """
    if not isinstance(detector, DistanceDetector):
        raise TypeError("Expected a fitted DistanceDetector")
    if not np.isfinite(alpha) or not 0 < alpha < 1:
        raise ValueError("alpha must be between zero and one")
    distances = detector.score(validation)["distance"].to_numpy()
    finite = distances[np.isfinite(distances)]
    rank = math.ceil((len(finite)+1)*(1-alpha))
    if not len(finite) or rank>len(finite):
        raise ValueError("Insufficient finite calibration observations for alpha")
    threshold = float(np.sort(finite)[rank-1])
    if threshold <= 0:
        raise ValueError("Calibration produced a nonpositive threshold")
    return replace(detector, threshold=threshold), {
        "threshold": threshold, "alpha": float(alpha), "order_statistic": rank,
        "calibration_rows": len(finite), "unscored_rows": len(distances)-len(finite),
        "calibration_flag_fraction": float((finite>threshold).mean()),
        "assumptions": "Separate reference-only calibration, exchangeable finite normal scores, fixed training fit. No guarantee under drift."
    }


def evaluate_detector(detector, data, labels):
    """Binary label 1 means anomalous, 0 means reference. Match by position."""
    scores = detector.score(data)
    y = np.asarray(labels)
    if y.ndim != 1 or len(y)!=len(scores) or not np.isin(y,[0,1]).all():
        raise ValueError("Supply one binary label per input row")
    keep = scores["flagged"].notna().to_numpy()
    flags = scores.loc[keep,"flagged"].to_numpy(dtype=bool)
    actual = y[keep].astype(bool)
    tp, fp = int((flags & actual).sum()), int((flags & ~actual).sum())
    tn, fn = int((~flags & ~actual).sum()), int((~flags & actual).sum())
    def ratio(a,b):
        return a/b if b else None
    return {"scored_rows": int(keep.sum()), "unscored_rows": int((~keep).sum()),
            "tp":tp,"fp":fp,"tn":tn,"fn":fn,
            "precision": ratio(tp,tp+fp), "recall":ratio(tp,tp+fn),
            "false_positive_rate":ratio(fp,fp+tn)}
