import pandas as pd
import pytest
from xplora import Condition,ConditionalRule,ContractRule,Readiness,assess,reconcile


def test_conditional_scope_and_failure():
    frame=pd.DataFrame({"status":["paid","pending",None,"paid"],"date":[1,None,None,None]})
    r=ConditionalRule("paid-date",(Condition("status","eq","paid"),),ContractRule("date","required",("date",)))
    result=assess(frame,[r])["rules"][0]
    assert result["outcome"]=="fail"
    assert (result["applicable_rows"],result["excluded_rows"],result["unknown_scope_rows"])==(2,1,1)
    frame.loc[3,"date"]=2
    assert assess(frame,[r])["rules"][0]["reason"]=="unknown_condition_scope"
    frame.loc[2,"status"]="pending"
    assert Readiness(frame,rules=[r],purpose="billing").verify()["after"]["status"]=="passed"


def test_boolean_logic_and_no_scope():
    frame=pd.DataFrame({"a":[None,1.,2.],"b":[0.,0.,0.],"x":[1,2,3]})
    r=ConditionalRule("scope",(Condition("a","gt",0),Condition("b","gt",0)),ContractRule("x","required",("x",)))
    assert assess(frame,[r])["rules"][0]["reason"]=="no_applicable_rows"
    assert assess(frame,[r])["rules"][0]["unknown_scope_rows"]==0


def test_reconciliation_exact_and_order_independent():
    a=pd.DataFrame({"id":[1,2,3,4],"amount":[1.,None,3.,float("inf")]})
    b=pd.DataFrame({"id":[4,2,5,1],"amount":[float("inf"),2.,4.,1.]})
    r=reconcile(a,b,keys=("id",),fields=("amount",))
    assert (r["matched_rows"],r["removed_keys"],r["added_keys"])==(3,1,1)
    assert r["changed_matched_rows"]==1 and r["unassessed_matched_rows"]==1
    assert r["fields"][0]["became_present"]==1
    assert r["fields"][0]["equal"]==1
    with pytest.raises(ValueError,match="unique"):
        reconcile(a,pd.concat([b,b]),keys=("id",),fields=("amount",))


def test_reconciliation_no_implicit_cast():
    with pytest.raises(ValueError,match="Incompatible"):
        reconcile(pd.DataFrame({"id":[1],"x":[1]}),pd.DataFrame({"id":["1"],"x":[1]}),keys=("id",),fields=("x",))
