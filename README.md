# Xplora

Xplora is a Python framework for auditable data readiness. It helps analysts, researchers and data teams investigate a dataset, assess it against requirements for a particular use, examine proposed transformations and verify the results before the data is used for reporting, research or modelling.

The original dataset remains separate from the prepared copy. A flagged observation does not authorise a change, and correcting one problem does not make an unrelated requirement pass.

## Interactive workspace preview

The readiness workspace shows policy outcomes, unresolved priorities, transformation impact and the decision history. The example below is an invented 200-rule browser-test dataset, with 50 deliberately failing completeness checks. The searchable outcomes table, paginated history and mobile workspace were captured from the running development report.

![Development report overview](docs/screenshots/overview-1440.jpg)

[Policy outcomes](docs/screenshots/rules-1440.jpg) · [Unresolved priorities](docs/screenshots/priorities-1440.jpg) · [Decision history](docs/screenshots/history-1440.jpg) · [Mobile view](docs/screenshots/overview-390.jpg)

[Browser verification](https://github.com/LeonardLeo/Xplora/actions/runs/48045180765) · [Development branch](https://github.com/LeonardLeo/Xplora/tree/portfolio/xplora-foundation)

The library is still in development and has not been released.

## Installation

Python 3.10–3.12 is currently tested. From a checkout of the development branch:

```bash
python -m pip install -e ".[test]"
python -m pip install "git+https://github.com/LeonardLeo/Xplora-Automated-EDA.git@889877f17ebc2f53720a5ed4ba4014a88bc955cb"
python -m pytest -q
```

The EDA engine is maintained in [Xplora-Automated-EDA](https://github.com/LeonardLeo/Xplora-Automated-EDA); the matching revision is pinned for integration testing. Version 0.1.0 is unreleased. Do not install an unrelated package of the same name from a public index.

## Quickstart: investigate, approve and verify

```python
import pandas as pd
from xplora import Policy, AcceptanceRule, ContractRule, Change, verify_snapshots

data = pd.DataFrame({
    "order_id": [1, 1, 2, 3],
    "amount": [100., 100., None, 80.],
})

policy = Policy(
    "order-export", "1.0", "Monthly reporting",
    (
        ContractRule("unique", "unique_key", ("order_id",)),
        AcceptanceRule("complete", "missing_fraction", 0., "amount"),
    ),
    max_row_loss_fraction=.25,
)

workflow = policy.start(data)
report = workflow.discover(missing_investigation=True)
plan = workflow.propose([
    Change("dedupe", "drop_duplicates", "Confirmed repeated export record",
           addresses=("unique",), evidence=(workflow.evidence_id,))
])
preview = workflow.preview(plan_id=plan, selected_ids=["dedupe"])
workflow.prepare(
    plan_id=plan,
    approved_ids=["dedupe"],
    approved_by="example reviewer",
    reason="Repeated export confirmed",
)
verification = workflow.verify()
record = workflow.document("readiness.json")
workflow.to_html("readiness.html")

print(verification["after"]["status"])
print(verify_snapshots(record, data, workflow.data, policy=policy))
```

The invented example removes one explicitly approved duplicate while leaving the missing amount untouched. The final status is **blocked**, because the completeness requirement still fails. Run `python examples/quickstart.py` for the tested example.

## The readiness workflow

| Stage | Responsibility |
| --- | --- |
| Discover | Produce EDA findings, settings and evidence links for the current dataset. |
| Diagnose | Assess explicit rules and distinguish failed from unassessed checks. |
| Decide | Propose changes with a reason, linked rules and optional discovery evidence. |
| Prepare | Preview alternatives and apply only the authorised operation subset to a copy. |
| Verify | Reassess the declared policy and compare the source with the prepared data. |
| Document | Export the decision history, verified outcomes and dataset fingerprints. |

A named, versioned `Policy` can be reused across data exports. Rules include completeness, uniqueness, cross-field comparisons, conditional constraints, exact arithmetic identities and foreign keys against local reference snapshots. A blocking rule that cannot be assessed does not pass. Plans can be exported with explicit opt-in and restored only against matching snapshots and policies; restoring a plan does not restore approval.

The HTML readiness report presents the current status, verified rules, unresolved priorities and transformation impact. The JSON record supports checksum and state-transition validation, and `verify_snapshots()` independently recomputes outcomes from supplied datasets.

## Standalone analytical and preparation tools

The readiness workflow is the primary interface for accountable decisions. Individual tools can also be used independently.

| Area | Functionality |
| --- | --- |
| Exploration | EDA engine, local HTML and JSON reports |
| Quality and contracts | Explicit column, key, reference, conditional and arithmetic constraints |
| Cleaning | Controlled filling, text stripping, duplicate and empty-record removal |
| Comparison | Schema, missingness, distribution distances and exact key-based reconciliation |
| Preparation | Training-fitted numeric and categorical preprocessing, dense or sparse outputs, validated JSON plans |
| Features | Deterministic expressions, correlation and VIF screening, fitted PCA |
| Statistics | Independent and paired mean comparisons, rank effects, proportion intervals and adjusted p-values |
| Anomaly screening | Fitted regularised distances, separate threshold calibration and labelled evaluation |
| Regression evaluation | Matched finite prediction metrics and baseline comparison |

Xplora does not train predictive models or replace BuildML. For modelling, split the data appropriately before fitting learned transformations and retain an untouched evaluation partition. See the [BuildML handoff guide](docs/buildml-handoff.md).

## Operational case study

The [UCI Bike Sharing case](https://github.com/LeonardLeo/Xplora/actions/runs/47793155076) uses real Capital Bikeshare hourly and daily rental records, with an explicitly defined complete-hour forecasting requirement.

| Check | Verified result |
| --- | ---: |
| Hourly records | 17,379 |
| Expected hourly slots | 17,544 |
| Missing slots | 165 |
| Daily records reconciled | 731 |
| Mismatched daily totals | 0 |
| Readiness against the complete-hour policy | Blocked |

All available hourly rental-count identities pass, and daily totals reconcile exactly. The complete-grid requirement nevertheless fails. No absent observations are manufactured. The case is an assessment against an illustrative policy, not a claim that the dataset's publisher promised uninterrupted hourly coverage.

Source: Fanaee-T, H. (2013). Bike Sharing [Dataset]. UCI Machine Learning Repository. [DOI 10.24432/C5W894](https://doi.org/10.24432/C5W894), CC BY 4.0. The workflow downloads the original archive and records its checksum.

## Documentation and scope

- [Readiness workflow and examples](docs/readiness.md)
- [API reference](docs/api.md)
- [Working with BuildML](docs/buildml-handoff.md)
- [Release checklist](docs/release-checklist.md)
- [Unreleased changelog](CHANGELOG.md)

Xplora is a local, in-memory library. Reports, plans and fingerprints can contain or reveal sensitive information. Integrity checks are not cryptographic signatures, authenticated approval or a full transformation replay. Passing a policy does not establish fitness for every use. Public release and licence selection require maintainer approval.

Interactive readiness (development): `workflow.to_interactive_html('readiness-workspace.html')` uses the same offline workspace engine as EDA. Install the matching EDA development revision. The existing `to_html()` remains a static export; the new interface is opt-in while being verified.
