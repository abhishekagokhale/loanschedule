# 0002. Licence under MIT

- **Status:** Accepted
- **Date:** 2026-12-03
- **Issue:** #1

## Context
- The library is free and open source, built for its own sake rather than commercial gain.
- Intended users include analysts at banks and lenders, whose legal teams routinely approve permissive licences and often restrict copyleft ones.

## Decision
- Licence the project under the MIT licence, declared in `pyproject.toml` as `license = "MIT"`.

## Alternatives considered
- **Apache-2.0:** includes an explicit patent grant, valued by some institutions, but is longer and adds notice requirements that this project doesn't need.
- **GPL / LGPL:** would block use inside many financial institutions.
- **MPL-2.0:** file-level copyleft adds friction without a clear benefit here.

## Consequences
- Anyone can use, modify and redistribute the library, including inside closed-source systems, as long as the licence notice is kept.
- The licence text is short and widely recognised, so it needs no explanation.
