# loanschedule

Extensible loan amortization schedule generator with pluggable amortization strategy, interest rate path or day count convention.

> **Status:** under active development. The first release is **0.1**; until then the package is not on PyPI.

## How the code fits together

Immutable records (`Loan`, `Schedule`, `Repayment`) are passed to plain functions, which return new records ([decision record 09](docs/design_decisions/09-records-and-functions.md)). Solid arrows mean "imports"; dashed arrows mean "raises errors defined in". Public modules may import internal ones, never the other way round.

```mermaid
flowchart TD
    subgraph public["Public: loanschedule"]
        schedule["schedule.py<br/>builds the schedule"]
        loan["loan.py<br/>inputs and checks"]
        exceptions["exceptions.py<br/>error types"]
    end
    subgraph internal["Internal: loanschedule.internal"]
        calculation["calculation.py<br/>the repayment loop"]
        validators["validators.py<br/>checks each input"]
        dates["dates.py<br/>due dates, month-end rule"]
        money["money.py<br/>Decimal rounding and context"]
    end
    schedule --> loan
    schedule --> calculation
    schedule --> money
    loan --> validators
    loan --> dates
    loan --> money
    calculation --> money
    validators --> money
    calculation -.-> exceptions
    validators -.-> exceptions
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup with uv, the slice-by-slice way of working, and conventions. Design decisions are recorded in [docs/design_decisions](docs/design_decisions/).

## Licence

[MIT](LICENSE)
