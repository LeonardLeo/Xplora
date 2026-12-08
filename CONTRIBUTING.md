# Contributing

Report reproducible issues with a small, non-sensitive example and the Python and dependency versions. Do not include private datasets or credentials.

Create a branch and install the development environment with `python -m pip install -e ".[test]"`. Install the EDA revision documented in the README before integration tests. Run `python -m pytest -q` and the relevant numerical or browser checks. Include a regression test for fixes, describe changes to public behaviour and update documentation when needed.

Keep computed statistics separate from presentation, preserve offline operation and avoid introducing unsupported analytical claims. Contributions must be your own work or material you have permission to submit under Apache-2.0. Identify third-party material and retain its required notices. See LICENSE section 5.
