import copy
import pandas as pd
import pytest
from xplora import Readiness, AcceptanceRule, Change, verify_record


def workflow(data,**opts):
    return Readiness(data,purpose="report",rules=[AcceptanceRule("missing","missing_fraction",0.,"amount")],**opts)


def test_replay_requires_exact_data_policy_and_new_approval(tmp_path):
    data=pd.DataFrame({"amount":[1.,None,3.]})
    w=workflow(data,require_preview=True)
    w.discover()
    plan=w.propose([Change("fix","fill","confirmed replacement","amount",2.,("missing",),(w.evidence_id,))])
    with pytest.raises(ValueError,match="include_sensitive"):
        w.export_plan()
    record=w.export_plan(tmp_path/"plan.json",include_sensitive=True)
    assert record["changes"][0]["value"]==2.
    restored=workflow(data,require_preview=True)
    with pytest.raises(ValueError,match="Evidence"):
        restored.restore_plan(record)
    restored.discover()
    assert restored.restore_plan(record)==plan
    with pytest.raises(ValueError,match="Preview"):
        restored.prepare(plan_id=plan,approved_ids=["fix"],approved_by="owner",reason="approved")
    restored.preview(plan_id=plan,selected_ids=["fix"])
    restored.prepare(plan_id=plan,approved_ids=["fix"],approved_by="owner",reason="approved")
    assert restored.verify()["after"]["status"]=="passed"
    assert restored.evidence_id is None
    assert verify_record(restored.document())
    with pytest.raises(ValueError,match="does not match"):
        workflow(data).restore_plan(record)
    tampered=copy.deepcopy(record)
    tampered["changes"][0]["value"]=9.
    with pytest.raises(ValueError,match="checksum"):
        workflow(data,require_preview=True).restore_plan(tampered)


def test_discard_and_preview_subset():
    data=pd.DataFrame({"amount":[1.,None],"text":[" a ","b"]})
    w=workflow(data,require_preview=True)
    plan=w.propose([Change("fix","fill","reason","amount",0.),
                    Change("strip","strip_text","reason","text")])
    w.preview(plan_id=plan,selected_ids=["fix"])
    with pytest.raises(ValueError,match="Preview"):
        w.prepare(plan_id=plan,approved_ids=["fix","strip"],approved_by="owner",reason="approved")
    w.discard_plan(reason="Needs review")
    assert w.document()["pending_plan"] is None
    with pytest.raises(ValueError,match="current plan"):
        w.prepare(plan_id=plan,approved_ids=["fix"],approved_by="owner",reason="approved")
    pd.testing.assert_frame_equal(w.data,data)
