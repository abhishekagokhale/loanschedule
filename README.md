# loanschedule

Extensible loan amortization schedule generator with pluggable amortization strategy, interest rate path or day count convention.

> **Status:** under active development. The first release is **0.1**; until then the package is not on PyPI.

## Planned for 0.1

- Build a full repayment schedule for a loan, exact to the penny, using `Decimal` arithmetic
- Five amortization strategies: annuity, straight line, interest-only, bullet and balloon
- Interest worked out per period or on actual days (Actual/365)
- Plug in your own interest rate path, interest convention or amortization strategy
- Export schedules to CSV
- No runtime dependencies: Python 3.11+ standard library only

Progress is tracked in the [v0.1 milestone](https://github.com/abhishekagokhale/loanschedule/milestone/1).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup with uv, the slice-by-slice way of working, and conventions. Design decisions are recorded in [docs/design/decisions](docs/design/decisions/).

## Licence

[MIT](LICENSE)
