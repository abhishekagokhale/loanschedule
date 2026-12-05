# 0006. Publish to PyPI with Trusted Publishing from GitHub Actions

- **Status:** Accepted
- **Date:** 2026-12-05
- **Issue:** #2

## Context
- Releases should be repeatable and safe: one command, no secrets to leak, and no accidental uploads.
- There is no placeholder release (decision record 0003), so the first real upload must work first time.

## Decision
- Publish from a GitHub Actions workflow (`release.yml`) using PyPI **Trusted Publishing**: PyPI trusts this repository's workflow directly, so no API tokens are created or stored.
- **Rehearse** on TestPyPI with a development version (`X.Y.0.devN`) from a manual run.
- **Release** by pushing a tag `vX.Y`. The workflow checks the tag matches the package version, publishes to TestPyPI first, then to PyPI only after a reviewer approves the protected `pypi` environment, which accepts `v*` tags only.
- Check distribution metadata with `twine check --strict` before uploading.

## Alternatives considered
- **API tokens stored as GitHub secrets:** work, but are long-lived secrets that can leak and must be rotated.
- **Publishing from a laptop with `uv publish`:** simple, but unrepeatable and depends on one machine's state.
- **Publishing on every merge to `main`:** too easy to release by accident.

## Consequences
- A release is a tag push plus one approval click.
- PyPI shows the release was built by this repository's workflow (provenance attestations).
- The name `loanschedule` isn't reserved until 0.1 is published; pending publishers don't reserve it.
- A mistyped tag fails before anything is uploaded.
