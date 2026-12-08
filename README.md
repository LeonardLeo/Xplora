# Xplora

Xplora is a Python framework for auditable data readiness. It helps analysts, researchers and data teams investigate a dataset, assess it against requirements for a particular use, examine proposed transformations and verify the results before the data is used for reporting, research or modelling.

The original dataset remains separate from the prepared copy. A flagged observation does not authorise a change, and correcting one problem does not make an unrelated requirement pass.

## Interactive readiness workspace

The example uses the Wine dataset from scikit-learn with deliberately introduced missingness and a repeated record. It demonstrates a controlled approval and verification workflow, not defects in the original dataset. After the repeated record is removed, 179 input records become 178 prepared records. The policy remains blocked because the alcohol completeness requirement is still unmet.

### Readiness overview

![Readiness overview with status, six workflow stages and verified rule outcomes](docs/screenshots/overview.jpg)

### Policy outcomes

![Verified policy outcomes with passed and failed rules](docs/screenshots/rules.jpg)

### Transformation impact

![Before-and-after counts and policy status, with missingness transitions](docs/screenshots/impact.jpg)

### Recorded approvals and audit trail

![Recorded approval with the operation, reason and row-loss fraction](docs/screenshots/approvals.jpg)

![Latest recorded events and searchable decision history](docs/screenshots/audit.jpg)

### Treatment comparison and decision evidence

The following views use a separate four-row test fixture with a missing amount and whitespace in a label. The recorded alternatives and approved fill demonstrate the decision workflow, rather than changes to the Wine dataset.

![Side-by-side treatment previews and policy outcomes](docs/screenshots/comparison.jpg)

![Recorded treatment decision ledger](docs/screenshots/ledger.jpg)

![Verified completeness changes after the approved fill](docs/screenshots/verified-completeness.jpg)

### Mobile workspace

<img src="docs/screenshots/mobile.jpg" alt="Mobile readiness report and recorded workflow stages" width="390">

[Unresolved priorities](docs/screenshots/priorities.jpg) · [Browser verification](https://github.com/LeonardLeo/Xplora/actions/runs/48095701766) · [Development implementation](https://github.com/LeonardLeo/Xplora/tree/portfolio/xplora-foundation)

The library remains unreleased. The report reflects recorded approvals. It does not authenticate the approver or automatically approve changes.


## Installation

Python 3.10–3.12 is currently tested. From a checkout of the development branch:

```bash
python -m pip install -e ".[test]"
python -m pip install "git+https://github.com/LeonardLeo/Xplora-Automated-EDA.git@ffadf38681c3e06f3ce2dee9f38b055303132b02"
python -m pytest -q
```

Once both intended packages are published, install the complete discovery workflow with `pip install "xplora[eda]"`. The base installation excludes the optional discovery engine. Until then use the pinned source installation above.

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
workflow.to_interactive_html("readiness-workspace.html")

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

A named, versioned `Policy` can be reused across data exports. Rules include completeness, uniqueness, cross-field comparisons, conditional constraints, exact arithmetic identities and foreign keys against local reference snapshots. A blocking rule that cannot be assessed does not pass. Plans can be exported with explicit opt-in and restored only against matching snapshots and policies. Restoring a plan does not restore approval.

The HTML readiness report presents the current status, verified rules, unresolved priorities and transformation impact. The interactive report also shows recorded treatment alternatives side by side, the decision ledger and before-and-after completeness and distribution evidence. Alternatives are compared within their own preview event. A preview does not authorise a change. The JSON record supports checksum and state-transition validation, and `verify_snapshots()` independently recomputes outcomes from supplied datasets.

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
- [Publication procedure](docs/publishing.md)
- [Unreleased changelog](CHANGELOG.md)

Xplora is a local, in-memory library. Reports, plans and fingerprints can contain or reveal sensitive information. Integrity checks are not cryptographic signatures, authenticated approval or a full transformation replay. Passing a policy does not establish fitness for every use. Public package release remains subject to final verification.

## Interactive reporting

`workflow.to_interactive_html('readiness-workspace.html')` exports the dedicated offline readiness workspace, with its own packaged renderer and assets. The EDA dependency remains available for discovery calculations. Use `to_html()` for the static report. Browser tests cover treatment comparisons, verified completeness changes, approval history and responsive navigation at widths of 320, 390, 768 and 1440 pixels. The exported workspace is read-only and cannot approve or apply treatments.

## Licence and citation

The original project software and documentation are available under [Apache 2.0](LICENSE). Third-party datasets and dependencies retain their own terms. See [NOTICE](NOTICE) for attribution and [CITATION.cff](CITATION.cff) for citation details. Version 0.1.0 remains unreleased.
