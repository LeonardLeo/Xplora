"""Executable readiness quickstart: correct a duplicate, retain an unresolved failure."""
from pathlib import Path
import pandas as pd
from xplora import Policy,AcceptanceRule,ContractRule,Change,verify_snapshots

data = pd.DataFrame({
    "order_id": [1, 1, 2, 3],
    "amount": [100., 100., None, 80.],
})
policy = Policy(
    "order-export", "1.0", "Monthly reporting",
    (ContractRule("unique", "unique_key", ("order_id",)),
     AcceptanceRule("complete", "missing_fraction", 0., "amount")),
    max_row_loss_fraction=.25,
)
workflow = policy.start(data)
report = workflow.discover(missing_investigation=True,
                           identifier_columns=("order_id",))
plan = workflow.propose([
    Change("dedupe", "drop_duplicates", "Confirmed repeated export record",
           addresses=("unique",), evidence=(workflow.evidence_id,))
])
preview = workflow.preview(plan_id=plan, selected_ids=["dedupe"])
assert preview["row_loss_fraction"] == .25
workflow.prepare(plan_id=plan, approved_ids=["dedupe"],
                 approved_by="example reviewer", reason="Repeated export confirmed")
verification = workflow.verify()
record = workflow.document()
assert verification["after"]["status"] == "blocked"
assert verify_snapshots(record, data, workflow.data, policy=policy)["verified"]
assert len(data) == 4 and len(workflow.data) == 3

output=Path("results/quickstart")
output.mkdir(parents=True,exist_ok=True)
report.to_html(output/"eda.html")
workflow.document(output/"readiness.json")
workflow.to_html(output/"readiness.html")
print("Xplora quickstart passed; unresolved completeness remains blocked")
