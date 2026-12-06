# Release checklist

- Confirm the latest EDA revision is verified and pin it in integration and package checks.
- Run numerical cross-checks, real-data workflows, supported-platform and older-dependency checks.
- Review EDA accessibility results and inspect actual screenshots; manual assistive technology testing remains separate.
- Review licence inventory and actual notices. Select the project licence with maintainer approval.
- Confirm PyPI names are available to the maintainer. Install both wheels together in a clean environment. Verify package metadata.
- Review API examples, documentation and README for consistency with the code.
- Keep Xplora model-agnostic. BuildML remains the model training and evaluation workflow. Do not publish without approval.
