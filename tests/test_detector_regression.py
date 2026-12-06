import numpy as np
import pandas as pd
import pytest
from xplora import DistanceDetector, regression_diagnostics


def test_detector_fits_only_training_and_preserves_index():
    rng = np.random.default_rng(42)
    x = rng.normal(size=400)
    train = pd.DataFrame({"x": x, "y": x + rng.normal(0, .08, len(x))})
    fitted = DistanceDetector.fit(train, columns=["x","y"])
    test = pd.DataFrame({"x": [0., 3., np.nan], "y": [0., -3., 1.]}, index=[1,1,2])
    before = test.copy()
    scores = fitted.score(test)
    assert scores.index.equals(test.index)
    assert scores.flagged.iloc[0] == False
    assert scores.flagged.iloc[1] == True
    assert pd.isna(scores.flagged.iloc[2])
    assert scores.distance.iloc[1] == pytest.approx(fitted.score(test.iloc[[1]]).distance.iloc[0])
    pd.testing.assert_frame_equal(test, before)


def test_detector_guards():
    train = pd.DataFrame({"x": range(20), "y": [1]*20})
    with pytest.raises(ValueError, match="Zero-MAD"):
        DistanceDetector.fit(train, columns=["x","y"])
    with pytest.raises(ValueError, match="Target"):
        DistanceDetector.fit(train, columns=["x","y"], target="y")


def test_regression_matched_baseline():
    result = regression_diagnostics([1.,2.,3.,4.], [2.,2.,1.,np.nan], baseline=[2.,2.,2.,2.])
    assert result["evaluated_rows"] == 3
    assert result["excluded_rows"] == 1
    assert result["mae"] == pytest.approx(1.)
    assert result["rmse"] == pytest.approx(np.sqrt(5/3))
    assert result["mean_signed_error"] == pytest.approx(-1/3)
    assert result["relative_mse_improvement"] == pytest.approx(-1.5)


def test_regression_constant_and_empty():
    assert regression_diagnostics([1.,1.],[1.,2.])["r2"] is None
    with pytest.raises(ValueError, match="No finite"):
        regression_diagnostics([np.nan], [1.])



def test_regression_tiny_scale():
    result = regression_diagnostics([1e-200, 2e-200, 3e-200],
                                    [1e-200, 3e-200, 3e-200])
    assert result["rmse"]/1e-200 == pytest.approx(np.sqrt(1/3))
    assert result["r2"] == pytest.approx(.5)
