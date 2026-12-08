import numpy as np
import pandas as pd
import pytest
from xplora import NumericPreprocessor, Xplora


def test_held_out_data_cannot_change_parameters():
    train = pd.DataFrame({"x": [1., 3., np.nan], "target": [0, 1, 0]})
    held_out = pd.DataFrame({"x": [100., np.nan, np.inf], "target": [1, 0, 1]}, index=[7, 7, 8])
    before = held_out.copy()
    plan = NumericPreprocessor.fit(train, columns=["x"], target="target")
    params = plan.parameters()
    transformed = plan.transform(held_out)
    assert transformed.x.tolist() == [100., 2., 2.]
    assert transformed.index.tolist() == [7, 7, 8]
    assert list(transformed) == ["x"]
    assert plan.parameters() == params
    pd.testing.assert_frame_equal(held_out, before)


def test_scaling_and_constant_feature():
    train = pd.DataFrame({"x": [1., 3., np.nan], "constant": [4., 4., 4.]})
    plan = Xplora(train).fit_numeric(columns=["x", "constant"], scale=True)
    transformed = plan.transform(train)
    assert transformed.x.mean() == pytest.approx(0.)
    assert transformed.x.std(ddof=0) == pytest.approx(1.)
    assert transformed.constant.tolist() == [0., 0., 0.]


def test_explicit_target_and_schema_guards():
    frame = pd.DataFrame({"x": [1, 2], "target": [1, 0]})
    with pytest.raises(ValueError, match="Target"):
        Xplora(frame, target="target").fit_numeric(columns=["target"])
    plan = NumericPreprocessor.fit(frame, columns=["x"])
    with pytest.raises(ValueError, match="incompatible"):
        plan.transform(pd.DataFrame({"x": ["1", "2"]}))
    with pytest.raises(ValueError, match="No finite"):
        NumericPreprocessor.fit(pd.DataFrame({"x": [np.nan, np.inf]}), columns=["x"])


def test_nullable_integer_and_empty_transform():
    plan = NumericPreprocessor.fit(pd.DataFrame({"x": pd.Series([1, 3, pd.NA], dtype="Int64")}), columns=["x"])
    assert plan.transform(pd.DataFrame({"x": pd.Series([pd.NA], dtype="Int64")})).x.tolist() == [2.]
    assert plan.transform(pd.DataFrame({"x": pd.Series([], dtype=float)})).shape == (0, 1)
