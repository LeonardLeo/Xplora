# Publishing version 0.1.0

The accepted main branch is the source of truth. Release preflight builds and checks both archives, verifies licence files and interactive assets, records SHA-256 hashes, probes both package indexes and installs each archive format outside the checkout. The workflow cannot publish.

## Account setup

1. Confirm the intended distribution name `xplora` is available to your account or already belongs to you. A missing project does not reserve a name.
2. Configure GitHub environments `testpypi` and `pypi`, restricted to main. Require maintainer approval for production.
3. Configure a pending Trusted Publisher on each index (or an existing project publisher). Owner: `LeonardLeo`; repository: `Xplora`; intended publishing workflow: `publish.yml`; environment: `testpypi` or `pypi`. Do not configure a publisher until the restricted publishing workflow has been reviewed, merged and the environment restrictions are in place.
4. Follow the official instructions: https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/

## Release order

Publish Automated EDA first. Verify its package ownership and exact version on the relevant index before resolving Xplora's optional EDA dependency. Do not resolve dependencies from a broad extra index.

Merge the release preparation only after checks pass. Run Release preflight from main. Inspect hashes, notice inventory, the two archives, and index observations. The separate Publish approved package workflow (`publish.yml`) is main-only and manually dispatched. It defaults to verification, requires the exact confirmation `xplora 0.1.0` for an upload, checks archive hashes and index observations, and restricts OIDC permissions to deployment jobs. It also requires EDA 0.1.0 on the selected index. Configure the environment approval rules before enabling the publisher. Select `testpypi` first, verify the upload, then separately approve a `pypi` run. Verify the published files and attestations, then record the version tag and release. Never overwrite a published version.

## Release record

Version 0.1.0 was published on 8 December 2026. Both the wheel and source distribution carry verified Trusted Publishing attestations.

- [PyPI](https://pypi.org/project/xplora/0.1.0/) · [production workflow](https://github.com/LeonardLeo/Xplora/actions/runs/48183292686)
- [TestPyPI](https://test.pypi.org/project/xplora/0.1.0/) · [test workflow](https://github.com/LeonardLeo/Xplora/actions/runs/48181833890)
- [GitHub release](https://github.com/LeonardLeo/Xplora/releases/tag/v0.1.0)
