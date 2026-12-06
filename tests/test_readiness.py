import pandas as pd
import pytest
from xplora import Readiness, AcceptanceRule, Change, verify_record


def test_explicit_approval_and_verified_record(tmp_path):
    data=pd.DataFrame({"income":[10.,None,20.,None,30.],"site":["A","B","A","B","A"],"outcome":[0,1,0,1,0]})
    original=data.copy(deep=True)
    workflow=Readiness(data,purpose="reporting",target="outcome",rules=[
        AcceptanceRule("income-completeness","missing_fraction",.1,"income",rationale="Required for report"),
        AcceptanceRule("row-floor","minimum_rows",5)])
    assert workflow.diagnose()["status"]=="blocked"
    report=workflow.discover()
    assert report.to_dict()["fields"]["income"]["missing_fraction"]==.4
    plan=workflow.propose([Change("fill-income","fill","Approved source convention","income",0.,("income-completeness",))])
    with pytest.raises(ValueError,match="current plan"):
        workflow.prepare(plan_id="invalid",approved_ids=["fill-income"],approved_by="analyst",reason="approved")
    workflow.prepare(plan_id=plan,approved_ids=["fill-income"],approved_by="analyst",reason="Confirmed source convention")
    assert workflow.document()["status"]=="verification_required"
    assert workflow.verify()["after"]["status"]=="passed"
    record=workflow.document(tmp_path/"audit.json")
    assert record["status"]=="passed"
    assert verify_record(record)
    record["events"][0]["details"]["status"]="passed"
    assert not verify_record(record)
    pd.testing.assert_frame_equal(data,original)


def test_unassessed_is_not_passed_and_review_status():
    frame=pd.DataFrame({"a":[1,None]})
    w=Readiness(frame,purpose="report",rules=[AcceptanceRule("missing","missing_fraction",0.,"absent")])
    assert w.verify()["after"]["status"]=="blocked"
    w=Readiness(frame,purpose="report",rules=[AcceptanceRule("missing","missing_fraction",0.,"a","review")])
    assert w.verify()["after"]["status"]=="review_required"


def test_protected_target_and_transaction():
    frame=pd.DataFrame({"x":[1.,None],"y":[0,1]})
    w=Readiness(frame,purpose="training",target="y",rules=[AcceptanceRule("row","minimum_rows",2)])
    with pytest.raises(ValueError,match="protected"):
        w.propose([Change("bad","fill","bad","y",0)])
    plan=w.propose([Change("fill","fill","reason","x",1.),Change("strip","strip_text","reason","x")])
    with pytest.raises(TypeError):
        w.prepare(plan_id=plan,approved_ids=["fill","strip"],approved_by="analyst",reason="approved")
    pd.testing.assert_frame_equal(w.data,frame)
    assert w.document()["pending_plan"]==plan
