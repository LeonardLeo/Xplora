import pandas as pd
from xplora import Readiness, AcceptanceRule, ContractRule, Change, verify_record


def test_integrated_exploration_to_policy_and_approved_change():
    data=pd.DataFrame({"site":["a"]*40+["b"]*60,
                       "reading":[None]*40+[20.]*60,
                       "other":[None]*40+[5.]*60,
                       "id":range(100)})
    w=Readiness(data,purpose="collection completeness",require_preview=True,
                rules=[AcceptanceRule("coverage","missing_fraction",.1,"reading"),
                       ContractRule("identity","unique_key",("id",))])
    report=w.discover(missing_investigation=True,
                      mixed_columns=("site","reading","id"),
                      subgroup_column="site",subgroup_fields=("reading","other")).to_dict()
    assert report["subgroups"]["covered_rows"]==100
    assert report["missing_investigation"]["fields"][0]["missing_fraction"]==.4
    assert w.diagnose()["status"]=="blocked"
    plan=w.propose([Change("known-source-replacement","fill",
                           "Fixture assumes confirmed constant reading from source",
                           "reading",20.,("coverage",),(w.evidence_id,))])
    assert w.preview(plan_id=plan,selected_ids=["known-source-replacement"])["policy_after"]["status"]=="passed"
    w.prepare(plan_id=plan,approved_ids=["known-source-replacement"],
              approved_by="fixture reviewer",reason="Confirmed fixture convention")
    assert w.verify()["after"]["status"]=="passed"
    assert verify_record(w.document())
    assert data.reading.isna().sum()==40
