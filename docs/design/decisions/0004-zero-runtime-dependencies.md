# 0004. No runtime dependencies in the core library

- **Status:** Accepted
- **Date:** 2026-12-03
- **Issue:** #1

## Context
- Users at lenders often work in locked-down environments where every new package needs approval.
- The core calculation only needs `decimal`, `datetime` and `dataclasses`, all in the standard library.

## Decision
- The core library depends on the Python standard library only: `dependencies = []`.
- Features that need third-party packages (for example charts, or DataFrame exports) will be optional extras, such as `pip install loanschedule[charts]`.
- Development tools (pytest, Hypothesis, ruff, mypy) live in the `dev` extra, not in runtime dependencies.

## Alternatives considered
- **Depending on pandas or NumPy:** convenient for exports and maths, but heavy, slow to install, and NumPy floats are unsuitable for money.

## Consequences
- Installing the library never pulls in other packages, so it's easy to approve and quick to install.
- A test (`test_package_has_no_runtime_dependencies`) fails if a runtime dependency is ever added.
- CSV export uses the standard library's `csv` module; richer exports wait for optional extras.
