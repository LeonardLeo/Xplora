import numpy as np
import pandas as pd
import pytest
from xplora import MixedPreprocessor, Xplora


def test_unseen_missing_and_type_distinction():
    train = pd.DataFrame({"x": [1., 3., np.nan], "group": [True, "true", None], "y": [0, 1, 0]})
    held = pd.DataFrame({"x": [100., np.nan, 5.], "group": ["new", None, "true"], "y": [1, 0, 1]}, index=[1, 1, 2])
    before = held.copy(deep=True)
    plan = MixedPreprocessor.fit(train, numeric_columns=["x"], categorical_columns=["group"], target="y")
    a, b = plan.transform(train), plan.transform(held)
    assert list(a) == list(b)
    assert b.n0.tolist() == [100., 2., 5.]
    assert b.c0_unknown.tolist() == [1, 0, 0]
    assert b.c0_missing.tolist() == [0, 1, 0]
    assert b.c0_level1.tolist() == [0, 0, 1]
    assert b.index.tolist() == [1, 1, 2]
    assert (b.drop(columns="n0").sum(axis=1) == 1).all()
    assert "category_values" not in plan.parameters()["categorical"][0]
    pd.testing.assert_frame_equal(held, before)


def test_guardrails_and_unknown_policy():
    train = pd.DataFrame({"group": ["a", "b"], "target": [1, 0]})
    with pytest.raises(ValueError, match="Target"):
        Xplora(train, target="target").fit_mixed(categorical_columns=["target"])
    with pytest.raises(ValueError, match="budget"):
        MixedPreprocessor.fit(train, categorical_columns=["group"], max_levels=1)
    plan = MixedPreprocessor.fit(train, categorical_columns=["group"], unknown="error")
    with pytest.raises(ValueError, match="Unseen"):
        plan.transform(pd.DataFrame({"group": ["c"]}))
    with pytest.raises(ValueError, match="budget"):
        plan.transform(train, max_output_cells=1)
    assert plan.transform(train.iloc[:0]).shape == (0, 4)


def test_reserved_tokens_are_literal_categories():
    frame = pd.DataFrame({"c": ["__missing__", "__unknown__", None]})
    plan = MixedPreprocessor.fit(frame, categorical_columns=["c"])
    out = plan.transform(frame)
    assert out.c0_missing.tolist() == [0, 0, 1]
    assert out.c0_unknown.tolist() == [0, 0, 0]
