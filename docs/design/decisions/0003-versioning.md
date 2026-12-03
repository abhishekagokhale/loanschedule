# 0003. First release is 0.1; major and minor releases only

- **Status:** Accepted
- **Date:** 2026-12-03
- **Issue:** #1

## Context
- The public API is new and may change between early releases.
- The project is small and maintained by one person, so the release process should stay simple.

## Decision
- The first release is **0.1**. Nothing is published before it.
- Only **major and minor releases** are made: 0.1, 0.2, 0.3 … then 1.0. **No patch releases.**
- Releases are referred to as **X.Y** in docs, issues, milestones and tags (`v0.1`).
- In code, the version string has three parts with the last always `0` (`__version__ = "0.1.0"`). Under [PEP 440](https://peps.python.org/pep-0440/) `0.1.0` and `0.1` are the same version, so `pip install loanschedule==0.1` works.
- Bug fixes ship in the next minor release.
- While the version is `0.x`, a minor release may change the public API, with changes listed in the changelog.
- Move to 1.0 once the public API is stable; after that, only major releases may break the API.

## Alternatives considered
- **Publishing an empty `0.0.1` first to reserve the name:** adds a release with nothing in it.
- **Patch releases for fixes:** useful for large projects with many users, but adds release overhead this project doesn't need.
- **Two-part version strings in code (`"0.1"`):** valid, but some tools expect three parts; the trailing `.0` costs nothing.

## Consequences
- Each GitHub milestone corresponds to exactly one minor (or major) version.
- Users can pin `loanschedule>=0.1,<0.2` to stay on one minor version.
- An urgent fix means bringing the next minor release forward rather than issuing a patch.
- The name isn't reserved on PyPI until 0.1 is published.
