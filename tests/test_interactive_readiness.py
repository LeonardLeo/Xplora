import pandas as pd
from xplora import Policy,AcceptanceRule

def test_interactive_readiness_keeps_record_intact():
    w=Policy("test","1","Reporting",(AcceptanceRule("coverage","missing_fraction",0.,"x"),)).start(pd.DataFrame({"x":[1.,None]}))
    w.verify()
    before=w.document()
    html=w.to_interactive_html()
    assert "report-data" in html and "Decision history" in html
    assert w.document()==before


def test_ledger_distinguishes_verification_from_approval():
    from xplora.readiness_report import readiness_html
    w = Policy("test", "1", "Reporting", (AcceptanceRule("coverage", "missing_fraction", 0., "x"),)).start(pd.DataFrame({"x": [1., None]}))
    w.verify()
    record = w.document()
    html = readiness_html(record)
    assert 'id="lifecycle"' in html
    assert "Treatment decision ledger" in html
    assert "<td>Verified</td>" in html
    assert "<td>Approved and applied</td>" not in html
    assert "an earlier verification does not establish current readiness" in html
    assert w.document() == record
