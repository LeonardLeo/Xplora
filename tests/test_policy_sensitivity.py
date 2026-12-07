import pandas as pd
import pytest
from xplora import Policy, AcceptanceRule, ContractRule, ConditionalRule, Condition, Change


def test_policy_roundtrip_and_version_binding(tmp_path):
    rules=(AcceptanceRule("rows","minimum_rows",2),
           ConditionalRule("paid",(Condition("status","eq","paid"),),ContractRule("date","required",("date",))))
    policy=Policy("billing","1.0","Billing export",rules)
    p=tmp_path/"policy.json"
    policy.save(p)
    loaded=Policy.load(p)
    assert loaded==policy
    data=pd.DataFrame({"status":["paid","pending"],"date":[1.,None]})
    w=loaded.start(data)
    assert w.verify()["after"]["status"]=="passed"
    assert w.document()["policy_definition_id"]==policy.to_dict()["policy_hash"]
    plan=w.propose([Change("fix","fill","source convention","date",0.)])
    record=w.export_plan(include_sensitive=True)
    other=Policy("billing","1.1","Billing export",rules).start(data)
    with pytest.raises(ValueError,match="does not match"):
        other.restore_plan(record)
    broken=policy.to_dict()
    broken["version"]="2"
    with pytest.raises(ValueError,match="checksum"):
        Policy.from_dict(broken)


def test_sensitivity_does_not_modify_or_authorise():
    data=pd.DataFrame({"amount":[1.,None,3.]})
    w=Policy("coverage","1","report",(AcceptanceRule("coverage","missing_fraction",0.,"amount"),)).start(data)
    plan=w.propose([Change("zero","fill","compare zero","amount",0.),Change("two","fill","compare two","amount",2.)])
    result=w.compare_previews(plan_id=plan,alternatives={"zero":["zero"],"two":["two"]})
    assert len(result["alternatives"])==2
    assert all(r["policy_after"]["status"]=="passed" for r in result["alternatives"])
    assert result["alternatives"][0]["after"]!=result["alternatives"][1]["after"]
    with pytest.raises(ValueError,match="Preview"):
        w.prepare(plan_id=plan,approved_ids=["zero"],approved_by="owner",reason="approved")
    pd.testing.assert_frame_equal(w.data,data)


def test_policy_duplicate_json_fields_rejected(tmp_path):
    path=tmp_path/"bad.json"
    path.write_text('{"name":"first","name":"second"}',encoding="utf-8")
    with pytest.raises(ValueError,match="Duplicate JSON"):
        Policy.load(path)
