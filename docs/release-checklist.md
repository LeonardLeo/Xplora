# Release checklist

- Confirm the latest EDA revision is verified and pin it in integration and package checks.
- Run numerical cross-checks, real-data workflows, supported-platform and older-dependency checks.
- Review EDA accessibility results and inspect actual screenshots; manual assistive technology testing remains separate.
- Review licence inventory and actual notices. Verify the approved Apache-2.0 licence.
- Confirm PyPI names are available to the maintainer. Install both wheels together in a clean environment. Verify package metadata.
- Review API examples, documentation and README for consistency with the code.
- Keep Xplora model-agnostic. BuildML remains the model training and evaluation workflow. Do not publish without approval.


## Release audit: 8 December 2026

The [recorded dependency review](https://github.com/LeonardLeo/Xplora/actions/runs/48085328962) reported no broken requirements and no known vulnerabilities in its scanned environment. This is a point-in-time result, not a guarantee of security.

| Installed distribution | Version in reviewed run | Licence metadata reported |
| --- | --- | --- |
| pandas | 2.3.3 | BSD classifier |
| NumPy | 2.4.6 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| SciPy | 1.17.1 | BSD classifier |
| python-dateutil | 4.0.0 | BSD-3-Clause |
| pytz | 2026.6 | MIT classifier |
| tzdata | 2026.6 | No expression or classifier in log; inspect full metadata and notice |

The enhanced inventory saves installed notice files, their SHA-256 hashes and metadata for review. It does not grant legal clearance. Review the actual notices from the new run, including bundled components of numerical libraries. The combined audit now installs the pinned EDA engine as well as Xplora. The earlier scan did not cover that combined environment.

### Remaining publication gates

- Apache-2.0 selected by the maintainer on 8 December 2026. The licence text and package metadata are prepared; verify both built distributions and third-party notices before publication.
- Confirm ownership and availability of the intended PyPI distribution name directly through the maintainer account. Search results alone do not establish name availability.
- Inspect the enhanced notice inventory and verify installed-wheel report exports and current integration workflows.
- Confirm the EDA pin against the final accepted revision before publishing and settle whether discovery remains an optional installation.
- Record the actual release decision separately from development branch acceptance. No PyPI upload or public release is authorised here.
