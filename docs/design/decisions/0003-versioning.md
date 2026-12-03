# 0003. First release is 0.1.0; major and minor releases only

- **Status:** Accepted
- **Date:** 2026-12-03
- **Issue:** #1

## Context
- The public API is new and may change between early releases.
- The project is small and maintained by one person, so the release process should stay simple.

## Decision
- The first release is **`0.1.0`**. Nothing is published before it.
- Only **major and minor releases** are made: `0.1.0`, `0.2.0`, `0.3.0` … then `1.0.0`. **No patch releases** (`0.1.1`).
- Versions keep three parts, with the last always `0`, so they follow [PEP 440](https://peps.python.org/pep-0440/) and look familiar to Python users.
- Bug fixes ship in the next minor release.
- While the version is `0.x`, a minor release may change the public API, with changes listed in the changelog.
- Move to `1.0.0` once the public API is stable; after that, only major releases may break the API.

## Alternatives considered
- **Publishing an empty `0.0.1` first to reserve the name:** adds a release with nothing in it.
- **Patch releases for fixes:** useful for large projects with many users, but adds release overhead this project doesn't need.
- **Two-part versions (`0.1`):** valid, but less familiar, and tools and users expect three parts.

## Consequences
- Each GitHub milestone corresponds to exactly one minor (or major) version.
- Users can pin `loanschedule>=0.1,<0.2` to stay on one minor version.
- An urgent fix means bringing the next minor release forward rather than issuing a patch.
- The name isn't reserved on PyPI until `0.1.0` is published.
