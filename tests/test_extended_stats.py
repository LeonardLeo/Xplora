import numpy as np
import pytest
from scipy import stats
from xplora import compare_paired, compare_ranks


def test_paired_uses_matched_finite_pairs():
    a = [5., 8., np.nan, 12., 15.]
    b = [2., 4., 9., 6., np.inf]
    result = compare_paired(a, b)
    expected = stats.ttest_rel([5., 8., 12.], [2., 4., 6.])
    assert result["pairs"] == 3
    assert result["excluded_pairs"] == 2
    assert result["mean_difference"] == pytest.approx(13/3)
    assert result["p_value"] == pytest.approx(expected.pvalue)


def test_paired_rejects_invalid_alignment_and_constant_differences():
    with pytest.raises(ValueError, match="equally"):
        compare_paired([1., 2.], [3.])
    with pytest.raises(ValueError, match="zero variance"):
        compare_paired([1., 2.], [2., 3.])


def test_rank_effect_ties_and_direction():
    result = compare_ranks([1., 2., np.nan], [2., 3.])
    assert result["probability_of_superiority"] == .125
    assert result["rank_biserial"] == -.75
    assert result["excluded_first"] == 1
    tied = compare_ranks([1., 1.], [1., 1.])
    assert tied["probability_of_superiority"] == .5
    assert tied["all_tied"] is True
    assert tied["p_value"] is None
