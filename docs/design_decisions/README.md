# Decision records

Short records of significant design decisions: what was decided, why, and what else was considered. One file per decision, numbered in the order they were made.

To add one, copy [`template.md`](template.md) to the next number and fill it in. Keep each record to about a page.

| # | Decision |
|---|---|
| [01](01-python-3.11-minimum.md) | Support Python 3.11 and later |
| [02](02-mit-licence.md) | Licence under MIT |
| [03](03-versioning.md) | First release is 0.1; major and minor releases only |
| [04](04-runtime-dependencies.md) | Add runtime dependencies deliberately |
| [05](05-dependency-management-with-uv.md) | Manage development dependencies with uv |
| [06](06-publishing-with-trusted-publishing.md) | Publish to PyPI with Trusted Publishing from GitHub Actions |
| [07](07-decimal-money-gbp-half-up.md) | Decimal money, GBP only, rounded half up to the penny |
| [08](08-exception-hierarchy.md) | One base exception with specific subclasses |
| [09](09-records-and-functions.md) | Immutable records and functions as the public interface |
| [10](10-column-oriented-schema.md) | A column-oriented layout with a fixed schema for DataFrames |
| [11](11-recalculate-on-rate-change.md) | Recalculate the equal repayment only when the rate changes |
