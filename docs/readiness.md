# Auditable data readiness

    from xplora import Readiness, AcceptanceRule, Change

    workflow = Readiness(data, purpose="Monthly operational reporting",
        rules=[AcceptanceRule("coverage", "missing_fraction", .1, "income",
                             rationale="Required for monthly totals"),
               AcceptanceRule("rows", "minimum_rows", 100)])

    report = workflow.discover()
    findings = workflow.diagnose()

    # Example only: a replacement is justified only if the source convention
    # and intended use support it. Zero is not a general missing-value remedy.
    plan = workflow.propose([
        Change("fill-income", "fill", "Source confirms missing denotes zero",
               column="income", value=0, addresses=("coverage",))
    ])
    preview = workflow.preview(plan_id=plan, selected_ids=["fill-income"])
    prepared = workflow.prepare(plan_id=plan, approved_ids=["fill-income"],
                                 approved_by="data steward", reason="Source convention confirmed")
    comparison = workflow.verify()
    record = workflow.document("readiness.json")

The six stages connect exploratory findings with declared policy, explicit changes and revalidation. The initial release covers four cleaning operations and five acceptance metrics. A failed or unassessed blocking rule prevents a passed policy. Review-level failures remain visible. Verification compares source and current acceptance results and missingness; it does not establish whether an imputation is statistically valid.

The source and current datasets are separate copies. Plans are bound to current data and cannot be reused after application. Approved operations execute in declared order; a failed operation does not commit any of the proposed data changes. The target cannot be directly filled or stripped, although explicitly approved row removal can affect the target distribution.

Exports include a hash-linked event chain and version-scoped dataset fingerprints. verify_record(record) detects inconsistent records, not adversarial rewriting with recomputed hashes. Caller-supplied approval is not authenticated. Treat hashes and metadata as potentially sensitive. Fill values are omitted from the exported record, so replay requires the original approved plan separately. This is a local audit record, not a regulated compliance system.

Preview executes the proposed subset on a disposable copy and returns before/after policy and descriptive distribution comparisons. It is not approval. The default cumulative row loss budget is zero; explicitly set `max_row_loss_fraction` for justified row removal. The budget is measured relative to the original dataset, not the preceding operation. Verification includes distribution comparisons, but a change in a distribution is not itself a pass or failure without a declared acceptance criterion.

## Composable table contracts

Combine AcceptanceRule with ContractRule for required fields, compound uniqueness, cross-column comparisons and foreign keys. For example:

```python
from xplora import ContractRule, Readiness
rules = [ContractRule("date-order", "compare", ("start", "end"), operator="le"),
         ContractRule("key", "unique_key", ("region", "order_id")),
         ContractRule("catalogue", "foreign_key", ("product_id",),
                      reference="products", reference_columns=("id",))]
workflow = Readiness(orders, rules=rules, purpose="Operational reporting",
                     references={"products": products})
```

Reference snapshots are copied and fingerprinted. Foreign keys require complete unique reference keys and compatible type families. No implicit string-to-number casts occur. Compound key violations count all rows with repeated complete keys. Missing rows fail by default; nulls="ignore" excludes them from the denominator. Empty or unavailable checks are unassessed. Thresholds are fractions of eligible rows. Evidence hashes from discovery can be attached to Change.evidence; evidence from a different dataset version is rejected. This validates linkage, not the substantive adequacy of a decision. No external reference database is contacted.

## Reusable change plans and approval gates

Set `require_preview=True` to require a dry run of the exact selected operation subset before approval. Use `workflow.evidence_id` after discovery to reference the current report. `export_plan(path, include_sensitive=True)` writes the pending proposal, including fill values, policy identifier, reference fingerprints and dataset fingerprint. Treat this as sensitive. `restore_plan(record)` accepts only matching policy, dataset and reference snapshots and locally known evidence; repeat discovery with the same settings when restoring evidence-linked plans. It restores a proposal, not an approval. Verify the caller and the source independently: hashes are consistency checks, not signatures. Use `discard_plan(reason=...)` to record a withdrawn proposal. A preview and new approval are still required when preview enforcement is enabled.

## Controlled real-data case

Run `python benchmarks/readiness_case.py` after installing the development dependencies and scikit-learn. The bundled Wine dataset is used with deliberately injected missingness and one repeated record. The workflow authorises only deduplication, verifies that the reference/key constraints pass, and leaves the overall dataset blocked because the required measurement remains missing. This is a controlled test of the decision workflow, not a real source-system incident or a claim about the Wine dataset's original quality.

## Conditional rules and dataset reconciliation

`ConditionalRule` applies a `ContractRule` only to rows matching explicit `Condition` predicates (all or any). Missing/nonfinite predicate inputs produce unknown scope, except explicit presence checks. Three-valued logic excludes known false conjunctions even if another predicate is unknown. Unknown scope or no applicable rows is unassessed, not passed. A known failure remains a failure even if additional scope is unknown. `reconcile(reference, current, keys=(...), fields=(...))` compares complete unique keys, added/removed keys and exact field transitions on matched rows. Numeric nonfinite comparisons are unassessed. No identifiers or row values are exported; there is no fuzzy matching or numeric tolerance.

## Priorities and readiness report

`workflow.priorities()` lists unresolved rules in policy order: blocking failures, blocking unknowns, review failures, review unknowns. It never compares numeric deviations across unrelated metrics or claims a probability of harm. `workflow.to_html(path)` exports an escaped offline summary of the current verified outcomes, pending-plan state and checksum-linked event history. `readiness_html(record, path)` checks the record first. Reports do not include raw data or full change plans; they can still reveal sensitive metadata. A pending plan or stale verification remains explicitly labelled. Exports refuse overwrite. Automated unit checks do not replace a manual visual/accessibility audit.

The readiness browser workflow checks the generated dashboard at desktop and mobile widths, keyboard navigation, overflow, external network requests and automated axe-core WCAG A/AA rules. It saves screenshots and machine-readable accessibility findings. Manual review remains required.

## Reusable policies and comparative previews

`Policy(name, version, purpose, rules, max_row_loss_fraction=0., require_preview=True)` bundles immutable rules and safeguards. Save/load checks a versioned JSON checksum; `policy.start(data, references=...)` binds the definition checksum into the session policy and change plans. Policy metadata is not authenticated. `workflow.compare_previews(plan_id=..., alternatives={'option A': ['change-a'], 'option B': ['change-b']})` compares independent subsets on the same current dataset. It returns policy results, distribution differences, row loss and operation audits, and does not authorise either alternative. An exact-subset preview is still required when configured. No statistical validity is inferred from an acceptance pass.

## Fingerprint and audit format v2

Readiness fingerprints encode supported scalar values with explicit type tags and length framing, preserving row order, index metadata, column types and categorical metadata. Unsupported scalar types fail explicitly; missing representations are normalised. The pandas version is part of the format. The v2 record verifier checks event sequencing, dataset transitions, evidence links, exact-preview requirements, row-loss limits and consistency with the reported final state. Older v1 records are not accepted by this development verifier. A fully rewritten internally consistent record is still possible; these checks are not authenticated approvals or signatures. Hashes can reveal information about guessable inputs.

## Independent snapshot verification and operational data

`verify_snapshots(record, source, current, policy=policy, references=...)` verifies the state-aware record, supplied data fingerprints and policy identity, then recomputes both acceptance assessments. This is a separate verification of supplied snapshots, not a full transformation replay or identity authentication. `ContractRule(..., 'sum_equals', ('total','part1','part2'))` checks an exact numeric identity with no floating tolerance; integer operands retain exact Python integer arithmetic. The operational case uses UCI Bike Sharing (Fanaee-T, 2013, DOI 10.24432/C5W894, CC BY 4.0) and assesses complete hourly grid coverage, exact count identities and daily reconciliation; raw data is downloaded from UCI and not committed.

The readiness dashboard formats fraction-based acceptance metrics as percentages, includes verified before/after impacts and readable decision summaries, and keeps wider tables horizontally scrollable on mobile instead of splitting headers into syllables. Policy JSON rejects duplicate object fields.

## Interactive reporting workspace

`workflow.to_interactive_html(path)` exports a self-contained workspace using the installed matching EDA engine. The existing static `to_html()` remains the default while this new interface undergoes acceptance testing. The interactive report separates verified current outcomes from historical evidence, proposals, treatment previews and recorded approvals. Tables paginate and search across the computed results, with mobile cards and configurable column visibility. Full JSON export preserves the original serialised record. Approvals are historical records, not interactive authorisation controls, and the report cannot modify the dataset or approval state.

The interactive overview presents verified rule counts and the first five policy priorities. Navigation retains report-local investigation controls; no browser storage or external service is used. Pending plans still prevent a readiness decision from being treated as final.
