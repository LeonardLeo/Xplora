# Xplora

Xplora is a Python toolkit for understanding and preparing tabular data. It connects exploratory analysis with explicit data-quality rules, cleaning operations and statistical comparisons. The original dataset is kept separate from the results of any transformation.

## Installation

Python 3.10 or later is required. Install from this repository while the package is under development.

```bash
python -m pip install -e ".[test]"
python -m pip install "git+https://github.com/LeonardLeo/Xplora-Automated-EDA.git@eb7aa829eba6c042fa84c9f91b54f9d9c8f675fd"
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
| Clean | Explicit filling, whitespace trimming and removal of empty or duplicate records |
| Stats | Welch independent-samples mean comparison, confidence interval and assumptions |
| Compare | Schema and missingness comparison |
| Reports | HTML and JSON through the EDA component |

## Direction

The library is intended to grow into a toolkit for data exploration, quality, preparation, statistics, feature investigation, dataset drift, visualisation and reports. Feature engineering, multivariate diagnostics, distribution drift and richer visualisations are not yet implemented. The task argument records analytical context but does not yet alter the analysis. There is no external network service or automated modelling in this version.

The current implementation works with in-memory DataFrames. Reports may contain sensitive aggregates even when individual category labels are omitted. Review them before sharing. Statistical tests require the assumptions described in their outputs; a small p-value alone does not establish causation or practical significance.
