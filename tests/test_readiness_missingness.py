import pandas as pd
from xplora import Readiness, AcceptanceRule

def test_readiness_discovery_identifies_systematic_missingness_without_automatic_treatment():
    frame=pd.DataFrame({"income":[None]*40+[20.]*60,"site":["a"]*40+["b"]*60})
    w=Readiness(frame,purpose="financial reporting",rules=[AcceptanceRule("coverage","missing_fraction",.1,"income")])
    report=w.discover(missing_investigation=True).to_dict()
    evidence=report["missing_investigation"]["fields"][0]
    assert evidence["missing_fraction"]==.4
    assert evidence["observed_associations"][0]["column"]=="site"
    assert w.verify()["after"]["status"]=="blocked"
    assert w.document()["status"]=="blocked"
    pd.testing.assert_frame_equal(w.data,frame)
