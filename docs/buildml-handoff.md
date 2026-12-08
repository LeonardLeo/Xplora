# Working with Xplora and BuildML

Xplora is a model-independent data investigation and preparation toolkit. Its standalone EDA engine produces findings and reports; Xplora adds explicit data-quality rules, deterministic transformations, dataset comparisons and reusable preprocessing.

BuildML is a model-oriented workflow library. It manages dataset roles, partitions, fold-local preprocessing, model fitting and evaluation.

## An example of the handoff

Run Xplora's explicit data contract on a dataset before passing raw observations to BuildML. The contract below is illustrative: define rules for the actual collection process rather than copying arbitrary bounds.

```python
from xplora import Xplora, ColumnRule

workspace = Xplora(data, target="approved", task="classification")
report = workspace.quality({
    "age": ColumnRule(nullable=False, kind="numeric", minimum=18),
    "approved": ColumnRule(nullable=False, allowed=(0, 1)),
})
if not report["valid"]:
    raise ValueError("Review the data-quality findings before modelling")
workspace.eda().to_html("data-profile.html")
```

The report is descriptive; passing these checks does not establish that the dataset is suitable for every use. A full-data exploratory report may reveal holdout statistics, so use training-only exploration for decisions affecting a held-out evaluation.

For a modelling task, hand the raw accepted observations to BuildML and let its session manage the split and learned transformations.

```python
from buildml import Session
from sklearn.linear_model import LogisticRegression

session = Session.ingest(data)
session.set_roles({"age": "feature", "approved": "target"})
session.split(test_size=0.25, stratify=True, random_state=42)
session.impute(strategy="median")
session.scale(method="standard")
session.fit(LogisticRegression(max_iter=500), task="classification")
print(session.evaluate(partition="test").metrics)
```

Use a sufficiently large representative dataset. Select a split suited to the application (for example, grouped or time-ordered observations). Do not fit Xplora's preprocessing on the full dataset and then split it in BuildML. When choosing Xplora-fitted transformations instead, fit on training data only and preserve the evaluation partition; fold-local fitting remains necessary for cross-validation.

The BuildML example follows its published 2.7.0 Session interface. This guide describes a conceptual handoff, not a tested direct adapter or a mandatory dependency. Xplora works without BuildML.

## Installation status

Install Xplora from [PyPI](https://pypi.org/project/xplora/0.1.0/) with `python -m pip install xplora`. To include the optional discovery engine, use `python -m pip install "xplora[eda]"`. See the [installation guide](../README.md#installation) for source checkout instructions.
