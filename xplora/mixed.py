"""Training-fitted numeric and categorical feature preparation."""
from dataclasses import dataclass
import numpy as np
import pandas as pd
from ._frame import check_frame
from .preprocessing import NumericPreprocessor


def _token(value):
    if pd.isna(value):
        return None
    if isinstance(value, (bool, np.bool_)):
        return ("bool", "true" if value else "false")
    if isinstance(value, str):
        return ("text", value)
    raise ValueError("Categorical features must contain strings, booleans or missing values")


@dataclass(frozen=True)
class CategoryRule:
    column: str
    levels: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class MixedPreprocessor:
    numeric: NumericPreprocessor | None
    categories: tuple[CategoryRule, ...]
    unknown: str
    target: str | None

    @classmethod
    def fit(cls, frame, *, numeric_columns=(), categorical_columns=(), target=None,
            impute="median", scale=False, max_levels=50, unknown="indicator"):
        check_frame(frame)
        if isinstance(numeric_columns, str) or isinstance(categorical_columns, str):
            raise TypeError("Feature columns must be sequences, not strings")
        nums, cats = tuple(numeric_columns), tuple(categorical_columns)
        chosen = nums + cats
        if not chosen or len(set(chosen)) != len(chosen):
            raise ValueError("Select distinct feature columns")
        if target is not None and target in chosen:
            raise ValueError("Target must not be selected as a feature")
        if unknown not in ("indicator", "error"):
            raise ValueError("unknown must be indicator or error")
        if isinstance(max_levels, bool) or not isinstance(max_levels, int) or not 1 <= max_levels <= 1000:
            raise ValueError("max_levels must be between 1 and 1000")
        plan = NumericPreprocessor.fit(frame, columns=nums, target=target, impute=impute, scale=scale) if nums else None
        rules = []
        for name in cats:
            if name not in frame:
                raise ValueError(f"Missing categorical feature: {name}")
            levels = set()
            for v in frame[name]:
                token = _token(v)
                if token is not None:
                    levels.add(token)
                    if len(levels) > max_levels:
                        raise ValueError(f"Category budget exceeded: {name}")
            rules.append(CategoryRule(name, tuple(sorted(levels))))
        return cls(plan, tuple(rules), unknown, target)

    def transform(self, frame, *, max_output_cells=20_000_000):
        check_frame(frame)
        if isinstance(max_output_cells, bool) or not isinstance(max_output_cells, int) or max_output_cells < 1:
            raise ValueError("max_output_cells must be positive")
        width = (len(self.numeric.rules) if self.numeric else 0) + sum(len(r.levels)+2 for r in self.categories)
        if len(frame)*width > max_output_cells:
            raise ValueError("Output cell budget exceeded")
        result = {}
        if self.numeric:
            values = self.numeric.transform(frame)
            for i, name in enumerate(values):
                result[f"n{i}"] = values[name].to_numpy(copy=True)
        for j, rule in enumerate(self.categories):
            if rule.column not in frame:
                raise ValueError(f"Missing categorical feature: {rule.column}")
            tokens = [_token(v) for v in frame[rule.column]]
            codes = {level: i for i, level in enumerate(rule.levels)}
            missing_code, unknown_code = len(codes), len(codes)+1
            encoded = np.fromiter((missing_code if v is None else codes.get(v, unknown_code)
                                   for v in tokens), dtype=int, count=len(tokens))
            if self.unknown == "error" and (encoded == unknown_code).any():
                raise ValueError(f"Unseen category: {rule.column}")
            for i in range(len(codes)):
                result[f"c{j}_level{i}"] = (encoded == i).astype(np.uint8)
            result[f"c{j}_missing"] = (encoded == missing_code).astype(np.uint8)
            result[f"c{j}_unknown"] = (encoded == unknown_code).astype(np.uint8)
        return pd.DataFrame(result, index=frame.index.copy())

    def parameters(self, *, include_category_values=False):
        """Fitted schema; category values omitted by default."""
        mapping = []
        for j, rule in enumerate(self.categories):
            item = {"column": rule.column, "levels": len(rule.levels),
                    "outputs": [f"c{j}_level{i}" for i in range(len(rule.levels))]
                    + [f"c{j}_missing", f"c{j}_unknown"]}
            if include_category_values:
                item["category_values"] = [list(v) for v in rule.levels]
            mapping.append(item)
        return {"target": self.target, "unknown": self.unknown,
                "numeric": self.numeric.parameters() if self.numeric else None,
                "numeric_outputs": [f"n{i}" for i in range(len(self.numeric.rules))] if self.numeric else [],
                "categorical": mapping}
