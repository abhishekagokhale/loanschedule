# Building a schedule

Describe the loan with a `Loan`, then pass it to `build_schedule`.

```pycon
>>> from datetime import date
>>> from decimal import Decimal
>>> from loanschedule import Loan, build_schedule, total_interest
>>> loan = Loan(
...     original_principal=Decimal("200_000.00"),
...     annual_rate=Decimal("0.045"),
...     number_of_repayments=300,
...     start_date=date(2027, 1, 1),
... )
>>> schedule = build_schedule(loan)
>>> schedule.repayments[0].amount
Decimal('1111.66')
>>> total_interest(schedule)
Decimal('133500.69')
```

Loans, schedules and repayments are immutable records. Everything else is a function that takes one of them and returns a new value.

## The loan's inputs

Every input must be named. Money and rates are `Decimal` (see [Money and precision](money-and-precision.md)).

| Input | Required | Default | Meaning |
|---|---|---|---|
| `original_principal` | Yes | | The amount borrowed, greater than 0. Rounded to the penny, half up: £1,000.005 is lent as £1,000.01. |
| `annual_rate` | Yes | | The fixed yearly rate as a fraction: `Decimal("0.045")` is 4.5%. 0 or more, with at most 10 decimal places. |
| `number_of_repayments` | Yes | | How many repayments repay the loan: 300 is 25 years of monthly repayments. |
| `start_date` | Yes | | The date the loan starts, as a `date`. |
| `repayment_frequency` | No | `RepaymentFrequency.MONTHLY` | How often repayments fall due. |
| `loan_id` | No | `None` | An identifier of your choice, carried through to the schedule. |
| `scenario_label` | No | `"contractual"` | A name for this set of inputs, such as `"rates +2%"`. |
| `rounding_mode` | No | `decimal.ROUND_HALF_UP` | How money is rounded to the penny: the repayment, each month's interest and the principal. |

Inputs are checked when the `Loan` is created, so an invalid loan can't exist. Each error names the input, the value received and the fix:

```
InvalidInputError: annual_rate must have at most 10 decimal places, but received
Decimal('0.04500000001'), which has 11. Round it first, for example with .quantize(Decimal("1E-10")).
```

A valid loan can still be refused when its schedule is built, in one rare case: see "Loans that rounding would overpay" below.

## Inspecting a loan before building

Printing a loan shows every input, including the defaults you didn't pass. Python prints it on one line; it's wrapped here to fit:

```
Loan(original_principal=Decimal('200000.00'), annual_rate=Decimal('0.045'),
     number_of_repayments=300, start_date=datetime.date(2027, 1, 1),
     repayment_frequency=<RepaymentFrequency.MONTHLY: 12>, loan_id=None,
     scenario_label='contractual', rounding_mode='ROUND_HALF_UP')
```

These functions describe a loan without building its schedule:

| Function | Example | Meaning |
|---|---|---|
| `due_dates(loan)` | `(date(2027, 2, 1), …)` | The due date of every repayment |
| `maturity_date(loan)` | `date(2052, 1, 1)` | The last due date |
| `term_years(loan)` | `Decimal('25')` | Number of repayments ÷ repayments per year. Not rounded, so 301 monthly repayments gives `Decimal('25.08333333333333333333333333')`. |

Loans with the same inputs are equal (`==`).

## What-if scenarios

`dataclasses.replace` returns a copy with some inputs changed. The copy is checked like a new loan, and the original is unchanged.

```pycon
>>> import dataclasses
>>> higher_rates = dataclasses.replace(loan, annual_rate=Decimal("0.065"), scenario_label="rates +2%")
>>> build_schedule(higher_rates).repayments[0].amount
Decimal('1350.41')
```

## How the schedule is calculated

- **Due dates.** The first repayment falls due one month after `start_date`. Each due date keeps the start date's day of the month. When a month is shorter, the repayment falls due on its last day and returns to the original day afterwards: a loan starting on 31 January falls due on 28 February (29 in a leap year), 31 March, 30 April, and so on.
- **The repayment.** The equal repayment is worked out once, at the start, with the annuity formula (the same as Excel's `PMT`), and rounded to the penny. At 0%, it's the principal divided by the number of repayments.
- **Interest.** Each month's interest is the opening balance × yearly rate ÷ 12, rounded to the penny.
- **The split.** The rest of the repayment, after interest, repays principal.
- **The last repayment** is the opening balance plus that month's interest, so the loan closes at exactly 0.00. It differs from the equal repayment by the pennies that rounding moved along the way (£1,114.35 instead of £1,111.66 for the example above).
- **Checks.** Every repayment is checked to add up, and the schedule to end at 0.00. A failure raises `CalculationError`, which would mean a bug in the library (see [Exceptions](exceptions.md)).
- **Loans that rounding would overpay.** Rounding the repayment to the penny moves it by up to half a penny a month, and interest compounds that. For ordinary loans it only changes the last repayment by a few pounds. For a small loan at a high rate over a long term, it can matter a lot:
  - If the repayment was rounded up, it can repay the loan before the last repayment. `build_schedule` then raises `InvalidInputError`, naming the repayment that overpays and asking for fewer repayments or a larger principal. For example, £1,482.59 at 24% over 419 months, or £1.50 at 0% over 300 months (1p a month clears it by month 150).
  - If it was rounded down, the last repayment grows instead: £1,482.59 at 25% over 419 months ends with a last repayment of £1,513.48.

## What comes back

`build_schedule` returns a `Schedule` with two fields:

- `loan`: the `Loan` it was built from.
- `repayments`: a tuple with one `Repayment` per repayment period, in order. It's an ordinary tuple, so `len(schedule.repayments)`, `schedule.repayments[-1]`, `schedule.repayments[:12]` and `for row in schedule.repayments:` all work.

Building the same loan twice gives equal schedules. `total_interest(schedule)` and `total_repaid(schedule)` add up the repayments.

Each `Repayment` has these fields:

| Field | Type | Meaning |
|---|---|---|
| `repayment_number` | `int` | 1 for the first repayment, counting up |
| `accrual_start` | `date` | When interest starts accruing: the start date, then the previous due date |
| `due_date` | `date` | When the repayment falls due |
| `accrual_days` | `int` | Days from `accrual_start` to `due_date` |
| `opening_balance` | `Decimal`, 2 dp | The balance before the repayment |
| `annual_rate` | `Decimal`, 10 dp | The yearly rate applied |
| `amount` | `Decimal`, 2 dp | The repayment: interest paid plus principal repaid |
| `interest_paid` | `Decimal`, 2 dp | The month's interest |
| `interest_capitalised` | `Decimal`, 2 dp | Interest added to the balance instead of paid: 0.00 for these loans |
| `principal_repaid` | `Decimal`, 2 dp | The part of the repayment that reduces the balance |
| `closing_balance` | `Decimal`, 2 dp | The balance after the repayment |

## Columns for DataFrames

`to_columns(schedule)` lays a schedule out as columns: a `dict` with one list per column and one value per repayment. DataFrame libraries take it directly, and loanschedule doesn't depend on any of them:

```python
import polars as pl
import pandas as pd

pl.DataFrame(to_columns(schedule))
pd.DataFrame(to_columns(schedule))
```

The columns always come in this order:

| Column | Python type | Polars type | Comes from |
|---|---|---|---|
| `loan_id` | `str` or `None` | `String` | The loan, on every row |
| `scenario_label` | `str` | `String` | The loan, on every row |
| `repayment_number` | `int` | `Int64` | Each repayment |
| `accrual_start` | `date` | `Date` | Each repayment |
| `due_date` | `date` | `Date` | Each repayment |
| `accrual_days` | `int` | `Int64` | Each repayment |
| `opening_balance` | `Decimal`, 2 dp | `Decimal`, scale 2 | Each repayment |
| `annual_rate` | `Decimal`, 10 dp | `Decimal`, scale 10 | Each repayment |
| `amount` | `Decimal`, 2 dp | `Decimal`, scale 2 | Each repayment |
| `interest_paid` | `Decimal`, 2 dp | `Decimal`, scale 2 | Each repayment |
| `interest_capitalised` | `Decimal`, 2 dp | `Decimal`, scale 2 | Each repayment |
| `principal_repaid` | `Decimal`, 2 dp | `Decimal`, scale 2 | Each repayment |
| `closing_balance` | `Decimal`, 2 dp | `Decimal`, scale 2 | Each repayment |
| `original_principal` | `Decimal`, 2 dp | `Decimal`, scale 2 | The loan, rounded to the penny, on every row |
| `currency` | `str` | `String` | Always `"GBP"` |

- **Exact, fixed decimals.** Every money value has exactly 2 decimal places and every rate exactly 10, so each column has one fixed scale. Polars reads them as decimals rather than floats, so nothing is rounded on the way in.
- **Every row names its loan.** The loan's details repeat on every row, so schedules for several loans, or a loan and its what-ifs, can be stacked into one table and still be told apart.
- **An empty `loan_id`.** If the loan has no `loan_id`, that column holds `None` on every row, and Polars reads an all-`None` column as type `Null`. Give each loan a `loan_id`, or pass Polars a type for the column, such as `schema_overrides={"loan_id": pl.String}`.

## Wrong argument types

Every public function checks its argument's type. Passing something other than the record it expects raises `InvalidInputError`, rather than failing somewhere inside the library:

```
InvalidInputError: schedule must be a Schedule, but received None (NoneType).
Use, for example, build_schedule(loan).
```
