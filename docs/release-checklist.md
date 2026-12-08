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

### Pre-publication audit snapshot

See the [0.1.0 release record](publishing.md#release-record) for the completed publication and verification.

- Apache-2.0 selected by the maintainer on 8 December 2026. The licence text and package metadata are prepared; verify both built distributions and third-party notices before publication.
- Confirm ownership and availability of the intended PyPI distribution name directly through the maintainer account. Search results alone do not establish name availability.
- Inspect the enhanced notice inventory and verify installed-wheel report exports and current integration workflows.
- Confirm the EDA pin against the final accepted revision before publishing and settle whether discovery remains an optional installation.
- Record the actual release decision separately from development branch acceptance. No PyPI upload or public release is authorised here.

## Notice archive review

Reviewed the main-branch audit artifact from run 48101750754. The six third-party distributions contain 31 notice-file references. All referenced SHA-256 hashes matched the archived bytes. tzdata declares Apache-2.0 in its full metadata and includes an Apache notice. NumPy's wheel notice describes OpenBLAS and GCC runtime components (GPL with the GCC Runtime Library Exception and LGPL for libquadmath); top-level permissive metadata does not fully describe bundled components. The dateutil notice includes Apache-licensed portions alongside its BSD-3-Clause metadata. The project distributes its own pure-Python code and assets, not vendored runtime wheels or these binary libraries. Preserve dependency notices if redistributing any third-party components. This is a technical review of the sampled archives, not a legal opinion or a guarantee about future versions or other platform wheels.
