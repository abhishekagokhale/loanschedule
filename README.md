# loanschedule

Extensible loan amortization schedule generator with pluggable amortization strategy, interest rate path or day count convention.

> **Status:** under active development. The first release is **0.1**; until then the package is not on PyPI.

## Release plan

| Release | Adds |
|---|---|
| **0.1** | A complete repayment schedule for a fixed-rate, monthly annuity loan, exact to the penny with `Decimal` arithmetic; no runtime dependencies |
| 0.2 | Variable interest rates: plug in your own interest rate path; annuity repayments are recalculated when the rate changes |
| 0.3 | Plug in your own amortization strategy (how much is repaid each period) |
| 0.4 | Plug in your own interest convention (day counts), with Actual/365 built in |
| 0.5 | More built-ins: straight-line, interest-only, bullet and balloon repayment; quarterly and annual repayments |

Each release has a [milestone](https://github.com/abhishekagokhale/loanschedule/milestones). Ideas not yet planned into a release are labelled [`backlog`](https://github.com/abhishekagokhale/loanschedule/issues?q=is%3Aopen+label%3Abacklog).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup with uv, the slice-by-slice way of working, and conventions. Design decisions are recorded in [docs/design_decisions](docs/design_decisions/).

## Licence

[MIT](LICENSE)
