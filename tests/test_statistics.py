import numpy as np
import pandas as pd
import pytest
from xplora import adjust_pvalues, compare_proportions, inspect_features


def test_proportion_boundaries_and_direction():
    result = compare_proportions(0, 20, 20, 20)
    assert result["difference"] == -1
    low, high = result["confidence_interval"]
    assert -1 <= low <= high < 0
    with pytest.raises(ValueError):
        compare_proportions(21, 20, 1, 20)
    with pytest.raises(ValueError):
        compare_proportions(1.0, 20, 1, 20)


def test_multiple_testing_matches_known_values():
    p = [.04, .001, .02]
    assert adjust_pvalues(p) == pytest.approx([.04, .003, .04])
    assert adjust_pvalues(p, method="benjamini-hochberg") == pytest.approx([.04, .003, .03])
    assert adjust_pvalues([]) == []
    with pytest.raises(ValueError):
        adjust_pvalues([np.nan])


def test_vif_against_direct_regression():
    rng = np.random.default_rng(42)
    x = rng.normal(size=(200, 3))
    x[:, 1] += x[:, 0] * 0.7
    frame = pd.DataFrame(x, columns=["a", "b", "c"])
    found = inspect_features(frame)["vif"]
    centred = x - x.mean(axis=0)
    for i, item in enumerate(found):
        y = centred[:, i]
        other = np.delete(centred, i, axis=1)
        residual = y - other @ np.linalg.lstsq(other, y, rcond=None)[0]
        assert item["vif"] == pytest.approx(np.sum(y*y)/np.sum(residual*residual))
