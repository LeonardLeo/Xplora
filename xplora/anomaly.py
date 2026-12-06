"""Training-fitted, regularised distance screening for new numeric observations."""
from dataclasses import dataclass
import numpy as np
import pandas as pd
from ._frame import check_frame, numeric


def _matrix(frame, columns):
    check_frame(frame)
    if any(c not in frame or not numeric(frame[c]) for c in columns):
        raise ValueError("Missing or incompatible numeric feature")
    return frame[list(columns)].to_numpy(dtype=float, na_value=np.nan, copy=True)


@dataclass(frozen=True)
class DistanceDetector:
    columns: tuple[str, ...]
    magnitude: tuple[float, ...]
    median: tuple[float, ...]
    spread: tuple[float, ...]
    centre: tuple[float, ...]
    whitening: tuple[tuple[float, ...], ...]
    threshold: float
    training_rows: int
    reference_rows: int
    ridge: float

    @classmethod
    def fit(cls, frame, *, columns, target=None, threshold=4., ridge=.05,
            max_training_rows=50_000, seed=42):
        if isinstance(columns, str):
            raise TypeError("columns must be a sequence of names")
        columns = tuple(columns)
        if not 2 <= len(columns) <= 30 or len(set(columns)) != len(columns):
            raise ValueError("Specify 2 to 30 distinct numeric features")
        if target in columns:
            raise ValueError("Target cannot be a detector feature")
        if not np.isfinite(threshold) or threshold <= 0 or not 0 < ridge <= 1:
            raise ValueError("Invalid threshold or ridge")
        if isinstance(max_training_rows, bool) or not isinstance(max_training_rows, int) or max_training_rows < 10:
            raise ValueError("max_training_rows must be an integer of at least 10")
        check_frame(frame)
        sampled = frame.sample(n=max_training_rows, random_state=seed) if len(frame) > max_training_rows else frame
        matrix = _matrix(sampled, columns)
        matrix = matrix[np.isfinite(matrix).all(axis=1)]
        if len(matrix) < max(10, 2*len(columns)+1):
            raise ValueError("Insufficient complete training rows")
        magnitude = np.max(np.abs(matrix), axis=0)
        magnitude[magnitude == 0] = 1.
        scaled = matrix/magnitude
        median = np.median(scaled, axis=0)
        spread = 1.4826*np.median(np.abs(scaled-median), axis=0)
        if (spread <= 0).any():
            raise ValueError("Zero-MAD feature; choose varying training features")
        with np.errstate(over="ignore", invalid="ignore"):
            z = (scaled-median)/spread
        reference = z[np.isfinite(z).all(axis=1) & (np.abs(z) <= 4.5).all(axis=1)]
        if len(reference) < max(10, 2*len(columns)+1):
            raise ValueError("Insufficient trimmed reference rows")
        centre = reference.mean(axis=0)
        cov = np.cov(reference, rowvar=False)
        average = max(float(np.trace(cov)/len(columns)), 1e-12)
        eig, vec = np.linalg.eigh((1-ridge)*cov + ridge*average*np.eye(len(columns)))
        whitening = vec/np.sqrt(eig)
        return cls(columns, tuple(magnitude), tuple(median), tuple(spread), tuple(centre),
                   tuple(tuple(row) for row in whitening), float(threshold), len(sampled),
                   len(reference), float(ridge))

    def score(self, frame, *, max_rows=2_000_000):
        """Score without refitting. Missing or unrepresentable rows are unscored."""
        if isinstance(max_rows, bool) or not isinstance(max_rows, int) or max_rows < 1:
            raise ValueError("max_rows must be positive")
        if len(frame) > max_rows:
            raise ValueError("Scoring row budget exceeded")
        matrix = _matrix(frame, self.columns)
        complete = np.isfinite(matrix).all(axis=1)
        result = np.full(len(frame), np.nan)
        with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
            z = (matrix[complete]/self.magnitude-self.median)/self.spread
            projected = (z-self.centre) @ np.asarray(self.whitening)
            distances = np.linalg.norm(projected, axis=1)
        result[complete] = np.where(np.isfinite(distances), distances, np.nan)
        flags = pd.array(result > self.threshold, dtype="boolean")
        flags[~np.isfinite(result)] = pd.NA
        return pd.DataFrame({"distance": result, "flagged": flags}, index=frame.index.copy())
