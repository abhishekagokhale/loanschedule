# loanschedule

Extensible loan amortization schedule generator with pluggable amortization strategy, interest rate path or day count convention.

> **Status:** under active development. The first release is **0.1**; until then the package is not on PyPI.

## Quickstart

Until 0.1 is on PyPI, install it from GitHub:

```
pip install git+https://github.com/abhishekagokhale/loanschedule
```

Then describe a loan and build its schedule. This is [`examples/01_quickstart.py`](examples/01_quickstart.py):

```python
from datetime import date
from decimal import Decimal

from loanschedule import Loan, build_schedule, to_columns, total_interest, total_repaid

schedule = build_schedule(
    Loan(
        original_principal=Decimal("200_000.00"),
        annual_rate=Decimal("0.045"),
        number_of_repayments=300,
        start_date=date(2027, 1, 1),
    )
)

first, last = schedule.repayments[0], schedule.repayments[-1]
print(f"Monthly repayment: £{first.amount:,}")
print(
    f"First repayment:   £{first.interest_paid:,} interest, £{first.principal_repaid:,} principal"
)
print(f"Last repayment:    £{last.amount:,}, due {last.due_date}")
print(f"Total interest:    £{total_interest(schedule):,}")
print(f"Total repaid:      £{total_repaid(schedule):,}")

columns = to_columns(schedule)  # ready for pl.DataFrame(columns) or pd.DataFrame(columns)
print(f"As columns:        {len(columns)} columns of {len(columns['amount'])} rows")
```

It prints:

```
Monthly repayment: £1,111.66
First repayment:   £750.00 interest, £361.66 principal
Last repayment:    £1,114.35, due 2052-01-01
Total interest:    £133,500.69
Total repaid:      £333,500.69
As columns:        15 columns of 300 rows
```

See [Building a schedule](docs/guides/building-a-schedule.md) for every input, how the schedule is calculated, and the column layout for DataFrames.

## How the code fits together

Immutable records (`Loan`, `Schedule`, `Repayment`) are passed to plain functions, which return new records ([decision record 09](docs/design_decisions/09-records-and-functions.md)). Solid arrows mean "imports"; dashed arrows mean "raises errors defined in". Public modules may import internal ones, never the other way round.

```mermaid
flowchart TD
    subgraph public["Public: loanschedule"]
        schedule["schedule.py<br/>builds the schedule"]
        columns["columns.py<br/>schedule as columns"]
        loan["loan.py<br/>inputs and checks"]
        exceptions["exceptions.py<br/>error types"]
    end
    subgraph internal["Internal: loanschedule.internal"]
        calculation["calculation.py<br/>the repayment loop"]
        validators["validators.py<br/>checks each input"]
        dates["dates.py<br/>due dates, month-end rule"]
        money["money.py<br/>Decimal rounding and context"]
        column_schema["column_schema.py<br/>column names and kinds"]
    end
    schedule --> loan
    schedule --> calculation
    schedule --> money
    schedule --> validators
    columns --> schedule
    columns --> column_schema
    columns --> money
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
