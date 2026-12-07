import pandas as pd
from xplora import Policy,AcceptanceRule,ContractRule,Change,assess,verify_snapshots


def test_sum_identity_exact_large_integers_and_missing():
    data=pd.DataFrame({"total":pd.Series([2**63+1,3,None],dtype="UInt64"),
                       "a":pd.Series([2**63,1,1],dtype="UInt64"),"b":pd.Series([1,1,1],dtype="UInt64")})
    result=assess(data,[ContractRule("sum","sum_equals",("total","a","b"))])["rules"][0]
    assert result["violations"]==2
    assert result["eligible_rows"]==3


def test_independent_snapshot_verification():
    source=pd.DataFrame({"x":[1.,None]})
    policy=Policy("completeness","1","report",(AcceptanceRule("missing","missing_fraction",0.,"x"),))
    w=policy.start(source)
    plan=w.propose([Change("fill","fill","confirmed source","x",0.)])
    w.preview(plan_id=plan,selected_ids=["fill"])
    w.prepare(plan_id=plan,approved_ids=["fill"],approved_by="reviewer",reason="fixture")
    w.verify()
    record=w.document()
    assert verify_snapshots(record,source,w.data,policy=policy)["verified"]
    assert not verify_snapshots(record,source,w.data.assign(x=9.),policy=policy)["verified"]
    other=Policy("completeness","2","report",policy.rules)
    assert not verify_snapshots(record,source,w.data,policy=other)["verified"]
