import pandas as pd
import pytest
from xplora import ContractRule,AcceptanceRule,Change,Readiness,assess,verify_record


def test_composable_contracts_and_reference_snapshot():
    data=pd.DataFrame({"region":["UK","UK","FR"],"code":[1,1,3],
                       "start":[1,2,5],"end":[2,1,6]},index=[1,1,2])
    ref=pd.DataFrame({"r":["UK","FR"],"c":[1,2]})
    rules=[ContractRule("key","unique_key",("region","code")),
           ContractRule("order","compare",("start","end"),operator="le"),
           ContractRule("reference","foreign_key",("region","code"),reference="catalogue",reference_columns=("r","c")),
           AcceptanceRule("rows","minimum_rows",3)]
    w=Readiness(data,rules=rules,purpose="operations",references={"catalogue":ref})
    ref.loc[1,"c"]=3
    r=w.diagnose()
    assert r["status"]=="blocked"
    assert [v["violations"] for v in r["rules"][:3]]==[2,1,1]
    assert w.document()["reference_ids"]["catalogue"]
    assert verify_record(w.document())


def test_fail_closed_and_null_policy():
    data=pd.DataFrame({"a":[1,None,3],"b":[2,2,4]})
    rule=ContractRule("order","compare",("a","b"),operator="le",nulls="ignore")
    assert assess(data,[rule])["rules"][0]["eligible_rows"]==2
    missing=ContractRule("ref","foreign_key",("a",),reference="r",reference_columns=("id",))
    assert assess(data,[missing])["status"]=="blocked"
    assert assess(data,[missing],references={"r":pd.DataFrame({"id":[1,1]})})["rules"][0]["reason"]=="reference_key_not_complete_and_unique"
    assert assess(data,[missing],references={"r":pd.DataFrame({"id":["1","3"]})})["rules"][0]["reason"]=="incompatible_key_types"
    assert assess(data.iloc[:0],[rule])["status"]=="blocked"


def test_evidence_is_version_bound():
    data=pd.DataFrame({"amount":[1.,None,3.]})
    w=Readiness(data,purpose="report",rules=[AcceptanceRule("missing","missing_fraction",0.,"amount")])
    w.discover()
    evidence=w.document()["events"][-1]["details"]["report_hash"]
    with pytest.raises(ValueError,match="Evidence"):
        w.propose([Change("fix","fill","reason","amount",0.,evidence=("not-a-report",))])
    plan=w.propose([Change("fix","fill","source-confirmed","amount",0.,("missing",),(evidence,))])
    w.prepare(plan_id=plan,approved_ids=["fix"],approved_by="steward",reason="approved")
    assert w.verify()["after"]["status"]=="passed"
    with pytest.raises(ValueError,match="Evidence"):
        w.propose([Change("again","fill","reason","amount",1.,evidence=(evidence,))])


def test_large_integer_key_comparison():
    data=pd.DataFrame({"a":[2**53+1],"b":[2**53]})
    r=assess(data,[ContractRule("eq","compare",("a","b"),operator="eq")])
    assert r["rules"][0]["violations"]==1
