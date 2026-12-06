import pandas as pd
from xplora import Xplora


def test_grouped_temporal_report_from_parent(tmp_path):
    frame = pd.DataFrame({"station": ["a"]*6 + ["b"]*6,
                          "time": list(pd.date_range("2026-01-01", periods=6, freq="h"))*2,
                          "energy": [1., 2., 3., 1., 2., 3.]*2})
    xp = Xplora(frame, target="energy", task="forecasting")
    report = xp.eda(time_column="time", group_column="station", frequency="1h",
                    max_lags=1, seasonal_lags=(3,))
    assert report.to_dict()["temporal"]["groups_analysed"] == 2
    assert all(g["diagnostics"]["duplicate_timestamp_rows"] == 0
               for g in report.to_dict()["temporal"]["groups"])
    assert "Time-series diagnostics" in report.to_html(tmp_path / "report.html")
    pd.testing.assert_frame_equal(xp.data, frame)
