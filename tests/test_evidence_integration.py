import pandas as pd
from xplora import Policy,AcceptanceRule,Change,verify_record


def test_discovery_evidence_is_preserved_in_linked_record():
    frame=pd.DataFrame({"site":["a"]*30+["b"]*30,"amount":[None]*30+[1.]*30,"record_id":range(60)})
    policy=Policy("report","1","reporting",(AcceptanceRule("coverage","missing_fraction",.1,"amount"),))
    w=policy.start(frame)
    r=w.discover(missing_investigation=True,identifier_columns=("record_id",)).to_dict()
    evidence=w.document()["events"][-1]["details"]
    assert evidence["investigation_findings"]==r["investigation_findings"]
    assert evidence["report_hash"]==w.evidence_id
    assert any(f["code"]=="missingness_association" for f in evidence["investigation_findings"]["findings"])
    w.propose([Change("fill","fill","example only","amount",0.,("coverage",),(w.evidence_id,))])
    assert verify_record(w.document())
