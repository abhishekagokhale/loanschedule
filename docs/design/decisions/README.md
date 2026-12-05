# Decision records

Short records of significant design decisions: what was decided, why, and what else was considered. One file per decision, numbered in the order they were made.

**Status values:** `Proposed`, `Accepted`, `Superseded by NNNN`.

To add one, copy [`template.md`](template.md) to the next number and fill it in. Keep each record to about a page.

| # | Decision | Status |
|---|---|---|
| [0001](0001-python-3.11-minimum.md) | Support Python 3.11 and later | Accepted |
| [0002](0002-mit-licence.md) | Licence under MIT | Accepted |
| [0003](0003-versioning.md) | First release is 0.1; major and minor releases only | Accepted |
| [0004](0004-zero-runtime-dependencies.md) | No runtime dependencies in the core library | Accepted |
| [0005](0005-dependency-management-with-uv.md) | Manage development dependencies with uv | Accepted |
| [0006](0006-publishing-with-trusted-publishing.md) | Publish to PyPI with Trusted Publishing from GitHub Actions | Accepted |
| [0007](0007-decimal-money-gbp-half-up.md) | Decimal money, GBP only, rounded half up to the penny | Accepted |
| [0008](0008-exception-hierarchy.md) | One base exception with three specific exceptions | Accepted |
