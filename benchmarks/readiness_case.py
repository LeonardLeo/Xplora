"""Exercise a real bundled dataset with deliberately injected defects.

This is a controlled engineering case, not evidence about the actual data's
collection process or a recommendation to fill real missing observations.
"""
import json
from pathlib import Path
from sklearn.datasets import load_wine
from xplora import Readiness, AcceptanceRule, ContractRule, Change, verify_record


def main():
    original=load_wine(as_frame=True).frame
    # Simulate an incomplete export and duplicate record. Use explicit source
    # restoration only after a fictional steward confirms the defect.
    data=original.copy(deep=True)
    data["record_id"]=range(len(data))
    reference=data[["record_id"]].copy()
    # Duplicate one known row; the original observations remain unchanged.
    import pandas as pd
    data=pd.concat([data,data.iloc[[0]]],ignore_index=True)
    data.loc[data.target==0,"alcohol"]=float("nan")
    rules=[AcceptanceRule("alcohol-coverage","missing_fraction",0.,"alcohol"),
           ContractRule("record-key","unique_key",("record_id",)),
           ContractRule("reference","foreign_key",("record_id",),
                        reference="source",reference_columns=("record_id",))]
    w=Readiness(data,purpose="Controlled Wine export validation",rules=rules,
                references={"source":reference},max_row_loss_fraction=.01,require_preview=True)
    exploration=w.discover(missing_investigation=True,missing_min_group_rows=10,
                            mixed_columns=("alcohol","malic_acid","target"),
                            subgroup_column="target",subgroup_fields=("alcohol","malic_acid"),
                            subgroup_min_rows=10).to_dict()
    before=w.diagnose()
    plan=w.propose([Change("deduplicate","drop_duplicates","Injected exact repeated record",
                           addresses=("record-key",),evidence=(w.evidence_id,))])
    preview=w.preview(plan_id=plan,selected_ids=["deduplicate"])
    w.prepare(plan_id=plan,approved_ids=["deduplicate"],approved_by="case-study fixture",
              reason="Only the deliberately inserted repeated record is authorised for removal")
    verification=w.verify()
    record=w.document()
    assert before["status"]=="blocked"
    assert verification["rows_removed"]==1
    assert verification["after"]["status"]=="blocked"
    assert verify_record(record)
    assert next(r for r in verification["after"]["rules"] if r["id"]=="record-key")["outcome"]=="pass"
    assert next(r for r in verification["after"]["rules"] if r["id"]=="alcohol-coverage")["outcome"]=="fail"
    summary={"dataset":"scikit-learn Wine with deliberately injected missingness and duplicate",
             "original_rows":len(original),"input_rows":len(data),"output_rows":len(w.data),
             "before":before["rules"],"preview_row_loss":preview["row_loss_fraction"],
             "after":verification["after"]["rules"],"final_status":record["status"],
             "missingness_investigated":exploration["missing_investigation"]["investigated_fields"],
             "subgroup_coverage":exploration["subgroups"]["covered_rows"],"record_consistent":True}
    path=Path("results/readiness-case.json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    output=Path("results/showcase");output.mkdir(parents=True,exist_ok=True)
    w.to_interactive_html(output/"readiness.html")
    print(json.dumps(summary,allow_nan=False))


if __name__=="__main__":
    main()
