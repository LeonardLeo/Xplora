"""Explicit fitted numeric preprocessing, with no learning at transform time."""
from dataclasses import dataclass
import math

import numpy as np
import pandas as pd
from ._frame import check_frame, numeric


@dataclass(frozen=True)
class NumericRule:
    column: str
    fill: float
    centre: float
    scale: float


@dataclass(frozen=True)
class NumericPreprocessor:
    rules: tuple[NumericRule, ...]
    excluded_target: str | None = None

    @classmethod
    def fit(cls, frame, *, columns, target=None, impute="median", scale=False):
        check_frame(frame)
        if isinstance(columns, str):
            raise TypeError("columns must be a sequence of column names")
        columns = tuple(columns)
        if not columns or len(set(columns)) != len(columns):
            raise ValueError("Specify distinct numeric feature columns")
        if target is not None and target in columns:
            raise ValueError("Target must not be preprocessed as a feature")
        if impute not in ("median", "mean"):
            raise ValueError("impute must be median or mean")
        if not isinstance(scale, bool):
            raise TypeError("scale must be boolean")
        rules = []
        for name in columns:
            if name not in frame or not numeric(frame[name]):
                raise ValueError(f"Expected numeric feature: {name}")
            values = frame[name].to_numpy(dtype=float, na_value=np.nan, copy=True)
            observed = values[np.isfinite(values)]
            if not len(observed):
                raise ValueError(f"No finite training observations: {name}")
            fill = float(np.median(observed) if impute == "median" else np.mean(observed))
            completed = np.where(np.isfinite(values), values, fill)
            centre = float(np.mean(completed)) if scale else 0.
            spread = float(np.std(completed)) if scale else 1.
            if not all(map(math.isfinite, (fill, centre, spread))):
                raise ValueError(f"Nonfinite fitted parameters: {name}")
            rules.append(NumericRule(name, fill, centre, spread or 1.))
        return cls(tuple(rules), target)

    def transform(self, frame):
        """Return only selected features, preserving row order and index."""
        check_frame(frame)
        result = {}
        for rule in self.rules:
            if rule.column not in frame or not numeric(frame[rule.column]):
                raise ValueError(f"Missing or incompatible feature: {rule.column}")
            values = frame[rule.column].to_numpy(dtype=float, na_value=np.nan, copy=True)
            completed = np.where(np.isfinite(values), values, rule.fill)
            with np.errstate(over="ignore", invalid="ignore"):
                transformed = (completed-rule.centre)/rule.scale
            if not np.isfinite(transformed).all():
                raise ValueError(f"Nonfinite transformation: {rule.column}")
            result[rule.column] = transformed
        return pd.DataFrame(result, index=frame.index.copy())

    def parameters(self):
        """Return a new, JSON-compatible record of learned parameters."""
        return {"excluded_target": self.excluded_target,
                "features": [{"column": r.column, "fill": r.fill, "centre": r.centre,
                              "scale": r.scale} for r in self.rules]}
