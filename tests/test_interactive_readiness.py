import pandas as pd
from xplora import Policy,AcceptanceRule

def test_interactive_readiness_keeps_record_intact():
    w=Policy("test","1","Reporting",(AcceptanceRule("coverage","missing_fraction",0.,"x"),)).start(pd.DataFrame({"x":[1.,None]}))
    w.verify()
    before=w.document()
    html=w.to_interactive_html()
    assert "report-data" in html and "Decision history" in html
    assert w.document()==before
