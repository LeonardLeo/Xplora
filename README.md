# Xplora

**Auditable data readiness for reporting, research and machine learning.**

Before a dataset is used in a report or a predictive model, someone needs to establish whether it meets the requirements for that particular use. Xplora is a Python framework for that work. It brings data investigation, validation, preparation and verification into a single workflow, with a record of the evidence and decisions behind each change.

## Interactive workspace preview

The readiness workspace shows policy outcomes, unresolved priorities, transformation impact and the decision history. The example below is an invented 200-rule browser-test dataset, with 50 deliberately failing completeness checks. The searchable outcomes table, paginated history and mobile workspace were captured from the running development report.

![Development report overview](docs/screenshots/overview-1440.jpg)

[Policy outcomes](docs/screenshots/rules-1440.jpg) · [Unresolved priorities](docs/screenshots/priorities-1440.jpg) · [Decision history](docs/screenshots/history-1440.jpg) · [Mobile view](docs/screenshots/overview-390.jpg)

[Browser verification](https://github.com/LeonardLeo/Xplora/actions/runs/48045180765) · [Development branch](https://github.com/LeonardLeo/Xplora/tree/portfolio/xplora-foundation)

The library is still in development and has not been released.

## How it works

| Stage | What Xplora does |
| --- | --- |
| Discover | Investigate the dataset using the [Automated EDA engine](https://github.com/LeonardLeo/Xplora-Automated-EDA). |
| Diagnose | Assess data against explicit rules, including conditional requirements, unique keys and reference data. |
| Decide | Link proposed changes to findings and compare the likely effects of alternative treatments. |
| Prepare | Apply approved operations to a separate copy of the dataset. |
| Verify | Reassess the rules, reconcile records and compare the prepared data with the source. |
| Document | Produce an interactive readiness report and a machine-readable decision history. |

The framework also includes fitted numerical and categorical preprocessing, feature transformations, statistical comparisons, anomaly screening and regression evaluation. Learned transformations can be fitted on training data and reused on other partitions.

## A practical example

The development version supports reusable policies and explicit approval of changes:

```python
from xplora import Policy, AcceptanceRule, ContractRule, Change

policy = Policy(
    "order-export", "1.0", "Monthly reporting",
    (
        ContractRule("unique", "unique_key", ("order_id",)),
        AcceptanceRule("complete", "missing_fraction", 0., "amount"),
    ),
    max_row_loss_fraction=.25,
)

workflow = policy.start(orders)
workflow.discover(missing_investigation=True)
plan = workflow.propose([
    Change("dedupe", "drop_duplicates", "Confirmed repeated export record")
])
workflow.preview(plan_id=plan, selected_ids=["dedupe"])
workflow.prepare(
    plan_id=plan,
    approved_ids=["dedupe"],
    approved_by="Data reviewer",
    reason="Repeated export independently confirmed",
)
workflow.verify()
workflow.to_interactive_html("readiness.html")
```

Here, `orders` is a pandas DataFrame. Removing duplicates does not override an unresolved completeness failure. The final status depends on the declared policy, and the source data remains unchanged.

## Operational case study

Xplora was exercised on the UCI Bike Sharing dataset against a complete-hour forecasting policy. Of the 17,544 expected hourly slots, 17,379 were present. All 731 daily totals reconciled exactly, but the policy remained blocked because 165 hourly slots were absent. The workflow does not fabricate missing observations.

Source: Fanaee-T, H. (2013), [Bike Sharing](https://doi.org/10.24432/C5W894), UCI Machine Learning Repository, CC BY 4.0. The policy is an illustrative forecasting requirement.

## Project status

Xplora is under active development and has not been released as a package. The current implementation, installation instructions, full examples and technical documentation are available on the development branch.

- [Current implementation and full README](https://github.com/LeonardLeo/Xplora/tree/portfolio/xplora-foundation)
- [Readiness workflow documentation](https://github.com/LeonardLeo/Xplora/blob/portfolio/xplora-foundation/docs/readiness.md)
- [API reference](https://github.com/LeonardLeo/Xplora/blob/portfolio/xplora-foundation/docs/api.md)
- [Operational case study and generated reports](https://github.com/LeonardLeo/Xplora/actions/runs/47795334523)
- [Interactive report verification](https://github.com/LeonardLeo/Xplora/actions/runs/47852442979)

The framework runs locally. Audit checks verify internal consistency and supplied data snapshots; they do not authenticate approvers or guarantee suitability for every use.

Developed by [Leonard Onyiriuba](https://github.com/LeonardLeo).
