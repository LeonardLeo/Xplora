# Xplora API reference

All inputs are local pandas DataFrames unless a function explicitly accepts samples or counts. Columns have unique, nonempty string names. Functions return new outputs; the workspace owns a copy of the input.

## Workspace

| Interface | Result |
| --- | --- |
| Xplora(data, target=None, task=None) | Data workspace; task is classification, regression, forecasting, exploration or None |
| xp.data | Independent copy of the workspace data |
| xp.eda(**options) | Standalone EDA Report; install the matching EDA package first |
| xp.quality(rules, **options) | Rule-violation report |
| xp.clean(**options) | CleaningResult with data and operation audit |
| xp.features(**options) | Numeric redundancy, VIF and target-copy screening |
| xp.compare(current, **options) | Schema, missingness and distribution distances |
| xp.visualise(path=None, **options) | Missingness SVG |
| xp.report(path, **options) | Local HTML EDA report |
| xp.fit_numeric(**options) | Fitted NumericPreprocessor |
| xp.fit_mixed(**options) | Fitted MixedPreprocessor |

## Data preparation

- ColumnRule(nullable=True, unique=False, kind=None, minimum=None, maximum=None, allowed=None): explicit column contract. validate(frame, rules, allow_extra=True) reports violations.
- clean(frame, drop_duplicates=False, drop_empty_rows=False, drop_empty_columns=False, fill=None, strip_text=()): returns separate data and audit. No transformations by default.
- NumericPreprocessor.fit(frame, columns, target=None, impute="median", scale=False): finite mean or median imputation and optional standardisation. transform(frame) returns selected numeric features, preserving index.
- MixedPreprocessor.fit(frame, numeric_columns=(), categorical_columns=(), target=None, impute="median", scale=False, max_levels=50, unknown="indicator"): adds categorical indicators. transform(frame, max_output_cells=20000000) returns a dense DataFrame; transform_sparse(frame, max_stored_entries=20000000) returns a SciPy CSR matrix. feature_names() describes output order.
- save_plan(plan, path, include_sensitive=False) and load_plan(path): versioned validated JSON. Export needs explicit opt-in and refuses overwrite. Keep plans private.
- Feature(name, operation, columns) and derive_features(frame, features, target=None, max_output_cells=20000000): difference, ratio, product, log1p, sum, absolute, sqrt and square; returns derived DataFrame and audit. Undefined results become NaN.

## Diagnostics

- inspect_features(frame, target=None, threshold=.95, max_columns=50, max_rows=50000, seed=42): numeric pairs, VIF and target-copy candidates. These are screening signals, not verified leakage.
- compare_datasets(reference, current, max_rows=50000, max_levels=100, seed=42): descriptive schema and distribution comparisons. Numeric KS and Wasserstein distances; categorical total variation. Samples and exclusions are disclosed.
- missingness_chart(frame, path=None, max_columns=20): standalone SVG.

## Statistics

| Function | Method and output |
| --- | --- |
| compare_means(first, second, confidence=.95) | Welch independent t-test, mean difference and confidence interval |
| compare_paired(first, second, confidence=.95) | Paired t-test and mean-difference interval, matched finite pairs |
| compare_ranks(first, second) | Mann–Whitney U, two-sided asymptotic p-value and rank effect; p-value omitted for an entirely tied sample |
| compare_proportions(first_successes, first_total, second_successes, second_total, confidence=.95) | Newcombe-Wilson difference interval |
| adjust_pvalues(pvalues, method="holm") | Holm or Benjamini-Hochberg adjusted values in original order |

Independence, sampling assumptions and feature availability remain the caller's responsibility. Statistical results do not establish causality.

## Example: holdout-safe preparation

    import pandas as pd
    from xplora import MixedPreprocessor, Feature, derive_features

    train = pd.DataFrame({"cost": [10., 20., 30.], "items": [1, 2, 3], "region": ["a", "b", "a"]})
    test = pd.DataFrame({"cost": [40.], "items": [0], "region": ["new"]})
    rules = [Feature("unit_cost", "ratio", ("cost", "items"))]
    train_extra, _ = derive_features(train, rules)
    test_extra, _ = derive_features(test, rules)
    plan = MixedPreprocessor.fit(train.join(train_extra), numeric_columns=["unit_cost"],
                                 categorical_columns=["region"])
    x_train = plan.transform_sparse(train.join(train_extra))
    x_test = plan.transform_sparse(test.join(test_extra))

The zero denominator becomes missing, then receives the training-derived imputation. The unseen region has its own indicator. No test values change the learned plan.

- DistanceDetector.fit(frame, columns, target=None, threshold=4., ridge=.05, max_training_rows=50000, seed=42): fitted numeric distance screening; score(frame, max_rows=2000000) returns distances and nullable flags. Thresholds require validation.
- regression_diagnostics(observed, predicted, baseline=None): matched finite residual and baseline metrics; signed error is prediction minus observation.

- PCATransformer.fit(frame, columns, components=2, target=None, max_training_rows=50000, seed=42): training-only standardised PCA; transform(frame, max_rows=2000000) returns component scores and preserves index.
- calibrate_detector(detector, validation, alpha=.05): immutable threshold adjustment from separate reference-only calibration scores and audit.
- evaluate_detector(detector, data, labels): labelled confusion counts, coverage, precision, recall and false-positive rate.

## Readiness

- `Readiness(data, rules=..., purpose=..., target=None, max_row_loss_fraction=0.)`: explicit readiness session.
- `AcceptanceRule(id, metric, limit, column=None, severity='block', rationale='')`: acceptance criterion.
- `Change(id, operation, reason, column=None, value=None, addresses=())`: proposed operation.
- `discover`, `diagnose`, `propose`, `preview`, `prepare`, `verify`, `document`: see [readiness guide](readiness.md).
- `verify_record(record)`: checks consistency of the exported record, not authenticity.

`ContractRule` adds required-field, compound-key, cross-column and foreign-key constraints. `Readiness` accepts `references` and `require_preview`; `evidence_id`, `export_plan`, `restore_plan` and `discard_plan` support version-bound proposals. See the readiness guide for exact semantics and limitations.

## Versioned policies, reconciliation and verification

- `Policy(name, version, purpose, rules, max_row_loss_fraction=0., require_preview=True)`: reusable policy; `save`, `load`, `to_dict`, `from_dict` and `start` support local validated definitions.
- `Condition(column, operator, value=None)` and `ConditionalRule(id, conditions, rule, severity='block', rationale='', match='all')`: three-valued conditional contract scope.
- `ContractRule` also supports `sum_equals`: result column followed by 2–19 numeric operands, exact equality without tolerance.
- `reconcile(reference, current, keys=..., fields=..., max_rows=500000)`: exact key and field reconciliation with coverage and missingness transitions.
- `workflow.compare_previews(plan_id=..., alternatives=...)`: independent treatment comparisons, not authorisation.
- `workflow.priorities()` and `workflow.to_html(path=None)`: policy-based priorities and verified readiness report.
- `dataset_fingerprint(frame)`, `verify_record(record)`, `verify_snapshots(record, source, current, policy=..., references=None)`: typed snapshot identity, state-linked record checks and recomputed policy outcomes. These do not authenticate approvals.
