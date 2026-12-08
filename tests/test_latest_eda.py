import numpy as np
import pandas as pd
from xplora import Xplora


def test_latest_engine_temporal_anomaly_integration(tmp_path):
    frame = pd.DataFrame({"t": pd.date_range("2026-01-01", periods=6, freq="h"),
                          "x": [1., 2., 3., 4., 5., np.inf], "y": [1., 2., 3., 4., 5., 100.]})
    before = frame.copy()
    xp = Xplora(frame, task="forecasting")
    report = xp.eda(time_column="t", frequency="1h", anomaly_threshold=3.5)
    result = report.to_dict()
    assert result["temporal"]["lag_associations"][0]["paired_rows"] == 4
    assert result["multivariate_screening"]["complete_rows"] == 5
    assert "Time-series diagnostics" in report.to_html(tmp_path / "report.html")
    pd.testing.assert_frame_equal(xp.data, before)
    pd.testing.assert_frame_equal(frame, before)
