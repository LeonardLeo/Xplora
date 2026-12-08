import numpy as np
import pandas as pd
import pytest
from xplora import Xplora, ColumnRule, compare_means


def test_quality():
    frame = pd.DataFrame({"id": [1, 1, None], "age": [20, -5, 120]})
    xp = Xplora(frame)
    report = xp.quality({"id": ColumnRule(nullable=False, unique=True),
                         "age": ColumnRule(kind="numeric", minimum=0, maximum=110)})
    assert not report["valid"]
    assert {v["rule"]: v["count"] for v in report["issues"]} == {
        "missing_value": 1, "repeated_nonmissing_value": 2,
        "below_minimum": 1, "above_maximum": 1}
    pd.testing.assert_frame_equal(frame, xp.data)


def test_cleaning():
    frame = pd.DataFrame({"name": [" x ", " x ", None], "value": [1, 1, None]})
    xp = Xplora(frame)
    result = xp.clean(strip_text=("name",), drop_empty_rows=True, drop_duplicates=True)
    assert result.data["name"].tolist() == ["x"]
    assert len(result.audit) == 3
    pd.testing.assert_frame_equal(frame, xp.data)


def test_compare():
    xp = Xplora(pd.DataFrame({"a": [1, None], "b": [1, 2]}))
    result = xp.compare(pd.DataFrame({"a": [1., 2.], "c": [1, 2]}))
    assert result["added_columns"] == ["c"]
    assert result["removed_columns"] == ["b"]
    assert result["shared_columns"][0]["missing_fraction_change"] == -.5


def test_welch():
    r = compare_means([1, 2, 3, np.nan], [4, 5, 6])
    assert r["mean_difference"] == -3
    assert r["excluded_first"] == 1
    assert 0 <= r["p_value"] <= 1
    with pytest.raises(ValueError):
        compare_means([1, 1], [2, 2])


def test_invalid_frames():
    with pytest.raises(ValueError):
        Xplora(pd.DataFrame([[1, 2]], columns=["a", "a"]))
    with pytest.raises(ValueError):
        Xplora(pd.DataFrame({"a": [[1], [2]]}))
    with pytest.raises(ValueError):
        Xplora(pd.DataFrame({"x": [1]}), target="y")


def test_owned_data():
    frame = pd.DataFrame({"a": [1, 2]})
    xp = Xplora(frame)
    frame.loc[0, "a"] = 9
    copy = xp.data
    copy.loc[1, "a"] = 9
    assert xp.data["a"].tolist() == [1, 2]


def test_eda_integration(tmp_path):
    xp = Xplora(pd.DataFrame({"a": [1, 2, 3], "b": [2, 4, 6]}), target="b")
    assert xp.eda().to_dict()["target"]["name"] == "b"
    path = tmp_path / "report.html"
    xp.report(path)
    assert "Xplora-Automated EDA" in path.read_text()
