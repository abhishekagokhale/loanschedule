# loanschedule

Loan amortisation schedules in Python: fixed-rate monthly annuity loans, exact Decimal money, and DataFrame-ready output.

## What 0.1 can do

- **Build the full repayment schedule** of a fixed-rate loan repaid in equal monthly instalments (an annuity, such as a repayment mortgage), from its principal, yearly rate, number of repayments and start date.
- **Exact money.** Every amount is a `Decimal` rounded to the penny, never a float. Each repayment and the final balance are checked to add up, so a schedule that doesn't reconcile raises an error instead of being returned.
- **Clear errors.** Invalid inputs raise `InvalidInputError`, naming the value received and how to fix it.
- **Summaries:** due dates, maturity date and term before building; total interest and total repaid after.
- **DataFrame-ready output.** `to_columns(schedule)` gives 15 columns in a fixed order, ready for `pl.DataFrame(...)` or `pd.DataFrame(...)`. Polars reads the money and rate columns as exact decimals. loanschedule itself has no dependencies.
- **Interest-free loans,** such as buy now, pay later, work too.

## Install

```
pip install loanschedule
```

It needs Python 3.11 or later.

## Quickstart

Then describe a loan and build its schedule. This is [`examples/01_quickstart.py`](https://github.com/abhishekagokhale/loanschedule/blob/main/examples/01_quickstart.py):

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

See [Building a schedule](https://github.com/abhishekagokhale/loanschedule/blob/main/docs/guides/building-a-schedule.md) for every input, how the schedule is calculated, and the column layout for DataFrames. The [guides](https://github.com/abhishekagokhale/loanschedule/blob/main/docs/guides/) also cover money and precision, and the exceptions.

## Known limitations in 0.1

- **Equal monthly repayments only** (an annuity): no interest-only, straight-line, bullet or balloon loans, and no quarterly or annual repayments.
- **A fixed rate** for the whole term.
- **Interest is the yearly rate ÷ 12 each month,** whatever the month's length: there are no day-count conventions such as Actual/365.
- **Pounds sterling (GBP) only.**
- **No events during the loan:** no overpayments, payment holidays or rate changes.
- **Due dates follow the start date:** each repayment falls on the start date's day of the month (or the month's last day when it's shorter). A different repayment day can't be chosen.

## Contributing

See [CONTRIBUTING.md](https://github.com/abhishekagokhale/loanschedule/blob/main/CONTRIBUTING.md) for setup with uv, the slice-by-slice way of working, conventions and how the code fits together. Design decisions are recorded in [docs/design_decisions](https://github.com/abhishekagokhale/loanschedule/blob/main/docs/design_decisions/).

## Licence

[MIT](https://github.com/abhishekagokhale/loanschedule/blob/main/LICENSE)
