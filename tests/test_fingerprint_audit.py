import pandas as pd
from xplora import dataset_fingerprint,Readiness,AcceptanceRule,Change,verify_record
from xplora.readiness import _hash


def test_type_order_and_category_metadata_fingerprints():
    a=pd.DataFrame({"x":pd.Series([1,"1"],dtype=object)})
    b=pd.DataFrame({"x":pd.Series(["1","1"],dtype=object)})
    assert dataset_fingerprint(a)!=dataset_fingerprint(b)
    assert dataset_fingerprint(a)!=dataset_fingerprint(a.iloc[::-1])
    c=pd.DataFrame({"x":pd.Categorical(["a"],categories=["a","b"])})
    d=pd.DataFrame({"x":pd.Categorical(["a"],categories=["a","c"])})
    assert dataset_fingerprint(c)!=dataset_fingerprint(d)
    assert dataset_fingerprint(c)==dataset_fingerprint(c.copy(deep=True))


def test_rehashed_state_inconsistency_detected():
    w=Readiness(pd.DataFrame({"x":[1.,None]}),purpose="test",require_preview=True,
                rules=[AcceptanceRule("missing","missing_fraction",0.,"x")])
    plan=w.propose([Change("fix","fill","fixture","x",0.)])
    w.preview(plan_id=plan,selected_ids=["fix"])
    w.prepare(plan_id=plan,approved_ids=["fix"],approved_by="owner",reason="fixture")
    w.verify()
    record=w.document()
    assert verify_record(record)
    # Remove the mandatory preview then recompute every checksum.
    record["events"]=[e for e in record["events"] if e["stage"]!="preview"]
    prev=None
    for i,e in enumerate(record["events"],1):
        e.pop("hash");e["sequence"]=i;e["previous"]=prev
        e["hash"]=_hash(e);prev=e["hash"]
    record.pop("record_hash");record["record_hash"]=_hash(record)
    assert not verify_record(record)


def test_record_header_consistency():
    w=Readiness(pd.DataFrame({"x":[1]}),purpose="test",rules=[AcceptanceRule("rows","minimum_rows",1)])
    w.verify()
    record=w.document()
    record["status"]="blocked"
    record.pop("record_hash");record["record_hash"]=_hash(record)
    assert not verify_record(record)
