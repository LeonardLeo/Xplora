# Xplora

Xplora is a Python toolkit for understanding and preparing tabular data. It connects exploratory analysis with explicit data-quality rules, cleaning operations and statistical comparisons. The original dataset is kept separate from the results of any transformation.

## Installation

Python 3.10 or later is required. Install from this repository while the package is under development.

```bash
python -m pip install -e ".[test]"
python -m pip install "git+https://github.com/LeonardLeo/Xplora-Automated-EDA.git@04e71d3adf35b6b4d6d6042a7a651ae9ba9dbbb8"
python -m pytest -q
```

The EDA component is maintained in [Xplora-Automated-EDA](https://github.com/LeonardLeo/Xplora-Automated-EDA). Its exact development revision is pinned for integration testing; the parent does not contain a second implementation.

## Example

```python
import pandas as pd
from xplora import Xplora, ColumnRule

data = pd.DataFrame({
    "customer_id": [1, 2, 2],
    "amount": [100, 200, None],
})

xp = Xplora(data, target="amount")
report = xp.eda()
report.to_html("analysis.html")

quality = xp.quality({
    "customer_id": ColumnRule(nullable=False, unique=True),
    "amount": ColumnRule(kind="numeric", minimum=0),
})

# Deliberately fill missing amounts only if zero is valid for the use case.
result = xp.clean(fill={"amount": 0})
print(result.audit)
```

A quality report records the number of violations per rule without returning individual failing values. Cleaning returns a separate DataFrame and a record of the operations performed. Nothing is removed or filled by default.

## Current modules

| Module | Functionality |
| --- | --- |
| EDA | Local profiling through the standalone EDA component |
| Quality | Required fields, nullability, uniqueness, type, range and allowed values |
| Clean | Explicit cleaning with audit records; fitted numeric imputation and scaling |
| Stats | Welch mean comparison, Newcombe-Wilson proportion intervals and multiple-testing corrections |
| Compare | Schema, missingness and descriptive distribution distances |
| Features | Numeric redundancy, VIF and target-copy screening |
| Visuals | Standalone SVG missingness charts |
| Reports | HTML and JSON through the EDA component |

## Feature screening and dataset comparison

```python
features = xp.features(threshold=0.95)
xp.visualise("missingness.svg")
comparison = xp.compare(result.data)
```

The feature module flags highly correlated numeric pairs and exact copies of the target on observed pairs. It also estimates variance inflation factors (VIF) on a shared complete-case subset, where there are more observations than eligible predictors. VIF is a measure of linear redundancy; near-singular results are represented by a null value and an explicit flag. These checks do not establish target leakage or automatically discard a field.

Dataset comparison reports missingness and schema changes on all rows. It uses Kolmogorov–Smirnov distance and Wasserstein distance for finite numeric observations, and total variation distance for bounded categorical distributions. Distribution comparisons may use deterministic row samples; sample sizes are included. These distances quantify differences, not statistical significance. Category labels are not included in the result.

## Statistical comparisons

```python
from xplora import compare_means, compare_proportions, adjust_pvalues

difference = compare_means([4, 6, 8], [5, 7, 9])
conversion = compare_proportions(30, 200, 42, 200)
corrected = adjust_pvalues([0.01, 0.04, 0.15], method="holm")
```

The proportion interval uses the Newcombe method based on two Wilson intervals. It remains usable for boundary proportions such as zero successes. The input must represent independent units with one binary outcome each; an advertising click count divided by impressions is not necessarily such a sample. Holm controls the family-wise error rate. Benjamini–Hochberg controls the false discovery rate under independence or appropriate positive dependence. Define the family of tests before applying either correction.

## Direction

The library is intended to grow into a toolkit for data exploration, quality, preparation, statistics, feature investigation, dataset drift, visualisation and reports. The task is forwarded to the EDA component so numeric class labels can be treated as categories. Feature engineering, additional drift metrics and richer visualisations are future work. There is no external network service or automated modelling in this version.

The current implementation works with in-memory DataFrames. Reports may contain sensitive aggregates even when individual category labels are omitted. Review them before sharing. Statistical tests require the assumptions described in their outputs; a small p-value alone does not establish causation or practical significance.

## Preprocessing for machine learning

Split the data before learning imputation or scaling parameters. Use the same fitted plan for training, validation and test features.

```python
from xplora import NumericPreprocessor

plan = NumericPreprocessor.fit(train, columns=["amount", "age"],
                               target="outcome", impute="median", scale=True)
train_features = plan.transform(train)
test_features = plan.transform(test)
parameters = plan.parameters()
```

Only the selected numeric columns are returned, in their specified order, and the target cannot be selected when declared. Missing and infinite values are replaced using finite training observations. Standardisation uses the completed training data and a unit scale for constant features. All-missing training features, incompatible input types and nonfinite transformations are rejected. Neither fitting nor transforming modifies the source data. The caller remains responsible for splitting correctly and ensuring that feature availability precedes the prediction outcome.

### Mixed numeric and categorical features

```python
from xplora import MixedPreprocessor

plan = MixedPreprocessor.fit(train, numeric_columns=["amount"],
                             categorical_columns=["region"], target="outcome",
                             scale=True)
X_train = plan.transform(train)
X_test = plan.transform(test)
```

Categorical vocabularies are learned on training data only. Missing and unseen categories receive distinct indicator columns, or unseen values can be rejected with `unknown="error"`. String and boolean categories are kept distinct; numeric category codes should be converted explicitly by the caller if appropriate. Encoded names are positional and do not expose the original category labels. The fitted schema is inspectable through `parameters()`; revealing category values is opt-in. The fitted object itself retains its vocabularies, which may contain sensitive data. Output width and cell budgets limit dense one-hot encoding. For sparse output, use `transform_sparse()` instead of the dense `transform()` method.

### Reuse fitted preprocessing in another process

```python
from xplora import save_plan, load_plan

save_plan(plan, "preprocessing.json", include_sensitive=True)
restored = load_plan("preprocessing.json")
new_features = restored.transform(new_data)
```

The versioned JSON format stores the fitted numeric parameters and categorical vocabularies, including their types and order. It does not execute Python objects when loading. Invalid versions, nonfinite parameters, nonpositive scales, duplicate fields, incompatible targets and malformed category tokens are rejected. Plan size and feature counts are bounded. Export requires explicit opt-in and refuses to overwrite an existing file. Keep these files private: the learned values and category labels can reveal training-data information. Validation does not authenticate an untrusted file, so only use plans whose provenance you trust.

### Sparse encoding and feature expressions

```python
matrix = plan.transform_sparse(new_data)
names = plan.feature_names()
```

The SciPy CSR output has the same ordered features as the dense DataFrame. It stores one active indicator per categorical field per row, with a separate entry budget. A CSR matrix has no pandas index; keep the source index and feature names separately. Numeric inputs may still occupy dense temporary storage.

```python
from xplora import Feature, derive_features

features, audit = derive_features(
    data,
    [Feature("cost_per_item", "ratio", ("cost", "items"))],
    target="outcome"
)
```

Feature expressions support difference, ratio, product, log1p, sum, absolute value, square root and square. They return only the new columns and an audit of undefined or missing results. A zero denominator, invalid log domain or nonfinite result becomes missing, not zero. Existing names and declared targets are protected. These are deterministic expressions, not automatic feature selection; fit any subsequent imputation on training data alone.

## Additional statistical comparisons

`compare_paired(first, second)` evaluates matched mean differences using a paired t-test. Missing or nonfinite pairs are excluded together. `compare_ranks(first, second)` reports Mann–Whitney U, an asymptotic tie-corrected p-value and probability-of-superiority and rank-biserial effect estimates. If all pooled observations are identical, the rank effect is zero and the asymptotic p-value is omitted because the variance is zero. The rank test is not generally a test of medians. Check sample independence and the stated assumptions before interpreting results. See the [API reference](docs/api.md) for the public interfaces and limitations.

## Fitted anomaly screening and regression diagnostics

```python
from xplora import DistanceDetector, regression_diagnostics

detector = DistanceDetector.fit(train, columns=["load", "power"], threshold=4.)
scores = detector.score(test)
metrics = regression_diagnostics(y_test, predictions, baseline=baseline_predictions)
```

The distance detector learns robust marginal scaling and regularised covariance geometry on a trimmed, complete-case training reference. Scoring does not refit. Nonfinite observations are unscored, the source index is preserved, and the threshold is a caller-selected distance rather than a probability. Calibrate the threshold using an appropriate validation set before operational use. A flag is not proof of a data error. The fitted detector is not covered by the preprocessing JSON persistence format.

Regression diagnostics compare matched finite predictions and observations. They report MAE, RMSE, median absolute error, signed error, R² and under/overprediction fractions. When a baseline is supplied, the comparison uses the same matched rows and reports relative MSE improvement. Constant outcomes have undefined R²; a perfect baseline has undefined relative improvement. These metrics do not replace evaluation design or establish causality.

The cross-platform workflow checks the test suite on Windows and macOS using Python 3.11, in addition to the Linux Python-version matrix.

## Fitted dimensionality reduction and anomaly calibration

```python
from xplora import PCATransformer, calibrate_detector, evaluate_detector

pca = PCATransformer.fit(train, columns=["load", "power"], components=2)
train_components = pca.transform(train)
test_components = pca.transform(test)

calibrated, audit = calibrate_detector(detector, normal_validation, alpha=.05)
results = evaluate_detector(calibrated, labelled_test, anomaly_labels)
```

PCA learns scaling and component directions from complete training observations. It preserves row order and index; incomplete or unrepresentable new observations remain unscored. Repeated eigenvalues may have nonunique directions. The fitted PCA object is separate from the exploratory EDA PCA report and is not yet covered by JSON plan persistence.

Calibration uses an order statistic of finite scores from a separate reference-only validation set. With exchangeable normal scores, a fixed detector and a strict greater-than flag, the order-statistic rule controls marginal false flags at the requested level. It does not guarantee a particular test-set false-positive rate, detect anomalies by itself, or hold under distribution shift. Labelled evaluation reports confusion counts and coverage; unscored observations are excluded from the rates.

## Release checks

The real-data integration workflow uses bundled scikit-learn datasets; no dataset records are included in the repository. Dependency checks resolve the package's runtime requirements in an isolated environment and audit that resolved set against known advisories. An audit is a point-in-time check, not a guarantee of security. A public distribution licence and dependency licence review are required before release.

## Product boundaries

Xplora focuses on inspecting, validating and preparing data independently of a model workflow. Xplora-Automated-EDA is its standalone exploratory reporting engine. BuildML provides model-oriented sessions, fitting, cross-validation and evaluation, with its own preprocessing facilities. Use Xplora before or alongside any modelling framework, including BuildML; neither package currently requires BuildML. The optional numerical utilities are standalone checks, not an alternative model-training framework. Keep preprocessing learned from held-out observations out of training and cross-validation.

Reference numerical checks compare fitted PCA, preprocessing and regression metrics with scikit-learn. The minimum-version workflow verifies a representative older dependency set, and licence metadata is included with the dependency audit. See [release checklist](docs/release-checklist.md).

For the intended handoff to the model workflow, see [Working with Xplora and BuildML](docs/buildml-handoff.md). Release changes are listed in the [unreleased changelog](CHANGELOG.md).

## Auditable data readiness

Use `Readiness` to declare a purpose, assess explicit acceptance rules, investigate findings, propose changes, authorise selected operations, verify the resulting data and export a linked audit record. Rules can block or require review; an unassessed blocking rule cannot pass. Changes require a plan identifier, selected operation identifiers, an approver name and a reason. No automatic approval or mutation of the original data occurs.

See [the readiness workflow](docs/readiness.md). The first implementation covers scalar missingness, nonfinite values, duplicate fractions, distinctness and row-count thresholds. The audit records approvals as supplied by the caller; it does not authenticate people or provide tamper-proof storage. Policy satisfaction is conditional on the declared rules and is not universal data fitness.

Readiness plans support dry-run previews with policy and distribution comparisons. Row removal is prohibited by default through a zero cumulative row-loss budget; set a justified limit explicitly. Approval remains separate from preview.

Readiness also accepts composable `ContractRule` constraints: required fields, compound keys, cross-field comparisons and referential integrity against explicit local reference snapshots. Proposed changes can cite discovery report hashes, which must belong to the current data version. See [readiness guide](docs/readiness.md).

Optional mandatory-preview enforcement binds approval to the exact subset of operations previewed. Pending plans can be exported with explicit sensitive-data opt-in, restored against matching data and policy snapshots, and discarded with a reason. Restoring does not restore approval.

Conditional business rules support explicit all/any predicates and fail-closed unknown scope. Key-based reconciliation distinguishes added and removed records, value changes, missingness transitions and unassessed nonfinite comparisons.

`workflow.priorities()` separates blocking failures, blocking unknowns and review concerns without an arbitrary quality score. `workflow.to_html()` exports the current verified policy outcomes and linked decision history as an offline readiness dashboard.

Versioned reusable `Policy` definitions bind named organisational rules and safeguards to readiness sessions. Comparative previews examine alternative treatments independently without selecting or authorising a treatment.
