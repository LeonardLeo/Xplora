import pandas as pd
import pytest
from xplora import Readiness,AcceptanceRule,Change,readiness_html


def test_priority_and_dashboard(tmp_path):
    w=Readiness(pd.DataFrame({"x":[1,None]}),purpose="<script>unsafe</script>",
                rules=[AcceptanceRule("review","missing_fraction",0.,"x","review"),
                       AcceptanceRule("unknown","missing_fraction",0.,"absent"),
                       AcceptanceRule("block","missing_fraction",0.,"x")])
    assert [x["id"] for x in w.priorities()["issues"]]==["block","unknown","review"]
    assert "Current data has not been verified" in w.to_html()
    w.verify()
    html=w.to_html(tmp_path/"readiness.html")
    assert "BLOCKED" in html and "blocking_unknown" in html
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert "0 passed" in html
    with pytest.raises(FileExistsError):
        w.to_html(tmp_path/"readiness.html")
    record=w.document()
    record["status"]="passed"
    with pytest.raises(ValueError,match="Inconsistent"):
        readiness_html(record)


def test_dashboard_does_not_show_old_verification_as_current():
    w=Readiness(pd.DataFrame({"x":[1.,None]}),purpose="test",
                rules=[AcceptanceRule("required","missing_fraction",0.,"x")])
    w.verify()
    plan=w.propose([Change("fix","fill","test fixture","x",0.)])
    assert "VERIFICATION REQUIRED" in w.to_html()
    w.prepare(plan_id=plan,approved_ids=["fix"],approved_by="fixture",reason="test")
    assert "Current data has not been verified" in w.to_html()
    w.verify()
    assert "1 passed" in w.to_html()
