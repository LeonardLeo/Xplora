# Xplora architecture

The public workspace API accepts a DataFrame and optional task and target. It owns a copy and delegates analysis to individual modules. Standalone functions remain available for callers who do not need a workspace.

The EDA engine is a separate package. The parent integrates through its public API, rather than copying implementation files. Future releases should establish a version compatibility policy before publishing the packages.

## Module boundaries

- EDA: descriptive statistics, data profiling, relationships and diagnostics.
- Quality: deterministic, user-configurable validation rules.
- Clean: explicit transformations, output data and an operation audit.
- Stats: statistical tests, effect estimates and assumptions.
- Compare: schema, missingness and eventually distribution drift.
- Features: relevance, redundancy and leakage screening; no silent feature selection.
- Visuals: reusable chart construction.
- Reports: aggregate results and export, with privacy controls.

## Design constraints

Local by default. No hidden network requests. Do not silently infer a business rule, delete a record or replace a missing value. Separate descriptive observations from recommendations and changes. Bound expensive calculations and record approximations. Keep test fixtures separate from real-data examples. Treat data and derived reports as potentially sensitive.

## Release gates

Test across supported Python versions, check edge cases and input immutability, verify integration against a pinned EDA revision, benchmark representative datasets, document limitations and review packaging before release. A passing fixture test alone is not proof of general performance.
