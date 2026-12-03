# 0003. Claim the name with 0.0.1, then release 0.x versions

- **Status:** Accepted
- **Date:** 2026-12-03
- **Issue:** #1

## Context
- The package name needs reserving on PyPI before the first usable release.
- The public API is new and may change between early releases.

## Decision
- Publish an empty `0.0.1` to claim the name.
- Release usable versions as `0.1.0`, `0.2.0` and so on, using three-part versions that follow [PEP 440](https://peps.python.org/pep-0440/) and the spirit of semantic versioning.
- While the version is `0.x`, a minor release (`0.1` → `0.2`) may change the public API; patch releases (`0.1.0` → `0.1.1`) only fix bugs or add documentation.
- Move to `1.0.0` once the public API is stable.

## Alternatives considered
- **Starting at `0.1`:** two-part versions leave no room for patch releases.
- **Starting at `1.0.0`:** promises a stability the API doesn't have yet.

## Consequences
- Users can pin `loanschedule~=0.1.0` to receive fixes without API changes.
- Each milestone on GitHub corresponds to one version; release notes compare what was planned with what shipped.
