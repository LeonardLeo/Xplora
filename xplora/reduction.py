"""Training-fitted standardised PCA with explicit feature and missing-data contracts."""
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
class PCATransformer:
    columns: tuple[str, ...]
    magnitude: tuple[float, ...]
    centre: tuple[float, ...]
    scale: tuple[float, ...]
    directions: tuple[tuple[float, ...], ...]
    explained_variance_fraction: tuple[float, ...]
    reference_rows: int

    @classmethod
    def fit(cls, frame, *, columns, components=2, target=None,
            max_training_rows=50_000, seed=42):
        if isinstance(columns, str):
            raise TypeError("columns must be a sequence of names")
        columns = tuple(columns)
        if not 2 <= len(columns) <= 100 or len(set(columns)) != len(columns):
            raise ValueError("Specify 2 to 100 distinct features")
        if target in columns:
            raise ValueError("Target cannot be a PCA feature")
        if isinstance(components, bool) or not isinstance(components, int) or not 1 <= components <= len(columns):
            raise ValueError("Invalid component count")
        if isinstance(max_training_rows, bool) or not isinstance(max_training_rows, int) or max_training_rows < 3:
            raise ValueError("Invalid training row budget")
        check_frame(frame)
        sample = frame.sample(n=max_training_rows, random_state=seed) if len(frame)>max_training_rows else frame
        matrix = _matrix(sample, columns)
        matrix = matrix[np.isfinite(matrix).all(axis=1)]
        if len(matrix) <= components or len(matrix)<3:
            raise ValueError("Insufficient complete training rows")
        magnitude = np.max(np.abs(matrix), axis=0)
        magnitude[magnitude == 0] = 1.
        normal = matrix/magnitude
        centre = normal.mean(axis=0)
        scale = normal.std(axis=0, ddof=1)
        if (scale <= 0).any():
            raise ValueError("Constant training feature; select varying features")
        x = (normal-centre)/scale
        eig, vectors = np.linalg.eigh(x.T @ x/(len(x)-1))
        order = np.argsort(eig)[::-1]
        eig = np.maximum(eig[order], 0.)
        directions = vectors[:, order[:components]].T.copy()
        for direction in directions:
            if direction[np.argmax(np.abs(direction))] < 0:
                direction *= -1
        return cls(columns, tuple(magnitude), tuple(centre), tuple(scale),
                   tuple(tuple(row) for row in directions), tuple(eig[:components]/eig.sum()),
                   len(matrix))

    def transform(self, frame, *, max_rows=2_000_000):
        if isinstance(max_rows, bool) or not isinstance(max_rows, int) or max_rows < 1:
            raise ValueError("Invalid transform row budget")
        if len(frame)>max_rows:
            raise ValueError("Transform row budget exceeded")
        matrix = _matrix(frame, self.columns)
        keep = np.isfinite(matrix).all(axis=1)
        result = np.full((len(frame), len(self.directions)), np.nan)
        with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
            scores = ((matrix[keep]/self.magnitude-self.centre)/self.scale) @ np.asarray(self.directions).T
        scores[~np.isfinite(scores).all(axis=1)] = np.nan
        result[keep] = scores
        return pd.DataFrame(result, columns=[f"pc{i+1}" for i in range(len(self.directions))], index=frame.index.copy())
