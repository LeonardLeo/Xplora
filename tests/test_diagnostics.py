import json
import numpy as np
import pandas as pd
import pytest
from xplora import Xplora, inspect_features, missingness_chart, compare_datasets


def test_redundancy_and_copy():
    df = pd.DataFrame({"x": [1., 2., 3., 4., 5.], "duplicate": [2., 4., 6., 8., 10.],
                       "y": [1., 2., 3., 4., 5.]})
    result = inspect_features(df, target="y")
    assert result["correlated_pairs"][0]["pearson"] == pytest.approx(1)
    assert result["target_copy_candidates"][0]["column"] == "x"
    assert all(r["singular_or_near_singular"] for r in result["vif"])
    json.dumps(result, allow_nan=False)


def test_no_target_copy_on_constant_or_missing():
    df = pd.DataFrame({"a": [1, 1, 1], "y": [1, 1, 1]})
    assert inspect_features(df, target="y")["target_copy_candidates"] == []


def test_distribution_distances():
    a = pd.DataFrame({"x": [0., 1., 2.], "group": ["a", "a", "a"]})
    b = pd.DataFrame({"x": [10., 11., 12.], "group": ["b", "b", "b"]})
    r = compare_datasets(a, b)["shared_columns"]
    assert r[0]["distribution"]["ks_distance"] == 1
    assert r[0]["distribution"]["wasserstein_distance"] == 10
    assert r[1]["distribution"]["total_variation_distance"] == 1


def test_empty_and_category_limits():
    a = pd.DataFrame({"x": pd.Series([], dtype=float)})
    assert compare_datasets(a, a)["shared_columns"][0]["distribution"]["status"] == "insufficient_finite_values"
    b = pd.DataFrame({"a": list("abcd")})
    assert compare_datasets(b, b, max_levels=2)["shared_columns"][0]["distribution"]["status"] == "category_budget_exceeded"


def test_chart_escapes_and_writes(tmp_path):
    xp = Xplora(pd.DataFrame({"<script>": [None, 1]}))
    path = tmp_path / "missing.svg"
    svg = xp.visualise(path)
    assert "&lt;script&gt;" in svg and "<script>" not in svg
    assert "50.0%" in svg and path.read_text() == svg
    assert "No columns" in missingness_chart(pd.DataFrame())


def test_task_forwarded():
    xp = Xplora(pd.DataFrame({"x": [1, 2, 3, 4], "y": [0, 0, 1, 1]}),
                target="y", task="classification")
    result = xp.eda().to_dict()
    assert result["task"] == "classification"
    assert result["target"]["largest_class_fraction"] == .5


def test_integrated_visual_report_and_findings(tmp_path):
    frame = pd.DataFrame({"value": [1., 2., 3., 4., 100.], "blank": [None]*5})
    xp = Xplora(frame)
    report = xp.eda()
    assert sum(report.to_dict()["fields"]["value"]["histogram"]["counts"]) == 5
    assert any(f["column"] == "blank" and f["code"] == "all_missing" for f in report.to_dict()["findings"])
    html = xp.report(tmp_path / "report.html")
    assert "Suggested checks" in html and "Distribution" in html
    pd.testing.assert_frame_equal(frame, xp.data)
