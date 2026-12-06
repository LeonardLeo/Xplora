import numpy as np
import pandas as pd
import pytest
from xplora import PCATransformer, DistanceDetector, calibrate_detector, evaluate_detector


def test_fitted_pca_training_geometry_and_holdout():
    rng = np.random.default_rng(42)
    x = rng.normal(size=100)
    train = pd.DataFrame({"x": x, "y":2*x})
    plan = PCATransformer.fit(train, columns=["x","y"], components=2)
    assert plan.explained_variance_fraction == pytest.approx([1.,0.], abs=1e-12)
    test = pd.DataFrame({"x":[0.,100.,np.nan],"y":[0.,200.,1.]}, index=[1,1,3])
    before = test.copy()
    result = plan.transform(test)
    assert result.index.equals(test.index)
    assert result.iloc[1,0] == pytest.approx(plan.transform(test.iloc[[1]]).iloc[0,0])
    assert result.iloc[2].isna().all()
    pd.testing.assert_frame_equal(test,before)


def test_pca_schema_guards():
    frame = pd.DataFrame({"x":[1.,2.,3.],"y":[1.,1.,1.]})
    with pytest.raises(ValueError,match="Constant"):
        PCATransformer.fit(frame,columns=["x","y"])
    with pytest.raises(ValueError,match="Target"):
        PCATransformer.fit(frame,columns=["x","y"],target="y")


def test_calibration_and_independent_evaluation():
    rng = np.random.default_rng(123)
    train = pd.DataFrame(rng.normal(size=(400,2)),columns=["a","b"])
    val = pd.DataFrame(rng.normal(size=(199,2)),columns=["a","b"])
    detector = DistanceDetector.fit(train,columns=["a","b"])
    calibrated, audit = calibrate_detector(detector,val,alpha=.05)
    assert audit["order_statistic"] == 190
    assert audit["calibration_flag_fraction"] <= .05
    assert detector.threshold == 4.
    assert calibrated.whitening == detector.whitening
    test = pd.DataFrame({"a":[0.,100.,np.nan],"b":[0.,100.,1.]})
    results = evaluate_detector(calibrated,test,[0,1,1])
    assert results["tp"] == 1 and results["tn"] == 1
    assert results["unscored_rows"] == 1
    with pytest.raises(ValueError,match="Insufficient"):
        calibrate_detector(detector,val.iloc[:5],alpha=.01)
