# Building a schedule

A schedule is built in two steps: describe the loan with a `ScheduleBuilder`, then call `build_schedule()`.

```pycon
>>> from datetime import date
>>> from decimal import Decimal
>>> from loanschedule import ScheduleBuilder
>>> schedule = ScheduleBuilder(
...     original_principal=Decimal("200000.00"),
...     annual_rate=Decimal("0.045"),
...     number_of_repayments=300,
...     start_date=date(2027, 1, 1),
... ).build_schedule()
>>> schedule[0].amount
Decimal('1111.66')
>>> schedule.total_interest
Decimal('133500.69')
```

## The builder's inputs

Every input must be named. Money and rates are `Decimal` (see [Money and precision](money-and-precision.md)).

| Input | Required | Default | Meaning |
|---|---|---|---|
| `original_principal` | Yes | | The amount borrowed, greater than 0. Rounded to the penny. |
| `annual_rate` | Yes | | The fixed yearly rate as a fraction: `Decimal("0.045")` is 4.5%. 0 or more, with at most 10 decimal places. |
| `number_of_repayments` | Yes | | How many repayments repay the loan: 300 is 25 years of monthly repayments. |
| `start_date` | Yes | | The date the loan starts, as a `date`. |
| `repayment_frequency` | No | `RepaymentFrequency.MONTHLY` | How often repayments fall due. |
| `loan_id` | No | `None` | An identifier of your choice, carried through to the schedule. |
| `scenario_label` | No | `"contractual"` | A name for this set of inputs, such as `"rates +2%"`. |
| `rounding_mode` | No | `decimal.ROUND_HALF_UP` | How money is rounded to the penny. |

Inputs are checked when the builder is created, so an invalid builder can't exist. Each error names the input, the value received and the fix:

```
InvalidInputError: annual_rate must have at most 10 decimal places, but received
Decimal('0.04500000001'), which has 11. Round it first, for example with .quantize(Decimal("1E-10")).
```

## Inspecting a builder before building

A builder is a frozen dataclass, so printing it shows every input, including the defaults you didn't pass:

```pycon
>>> builder = schedule.builder
>>> builder
ScheduleBuilder(original_principal=Decimal('200000.00'), annual_rate=Decimal('0.045'),
number_of_repayments=300, start_date=datetime.date(2027, 1, 1),
repayment_frequency=<RepaymentFrequency.MONTHLY: 12>, loan_id=None,
scenario_label='contractual', rounding_mode='ROUND_HALF_UP')
```

It also answers questions about the loan without building it:

| Property | Example | Meaning |
|---|---|---|
| `repayments_per_year` | `12` | From `repayment_frequency` |
| `term_years` | `Decimal('25')` | Number of repayments ÷ repayments per year |
| `due_dates` | `(date(2027, 2, 1), …)` | The due date of every repayment |
| `maturity_date` | `date(2052, 1, 1)` | The last due date |

Builders with the same inputs are equal (`==`).

## What-if scenarios

`replace()` returns a copy with some inputs changed, checked like a new builder. The original is unchanged.

```pycon
>>> higher_rates = builder.replace(annual_rate=Decimal("0.065"), scenario_label="rates +2%")
>>> higher_rates.build_schedule()[0].amount
Decimal('1350.41')
```

## How the schedule is calculated

- **Due dates.** The first repayment falls due one month after `start_date`. Each due date keeps the start date's day of the month. When a month is shorter, the repayment falls due on its last day and returns to the original day afterwards: a loan starting on 31 January falls due on 28 February (29 in a leap year), 31 March, 30 April, and so on.
- **The repayment.** The level repayment is worked out once, at the start, with the annuity formula (the same as Excel's `PMT`), and rounded to the penny. At 0%, it's the principal divided by the number of repayments.
- **Interest.** Each month's interest is the opening balance × yearly rate ÷ 12, rounded to the penny.
- **The split.** The rest of the repayment, after interest, repays principal.
- **The last repayment** is the opening balance plus that month's interest, so the loan closes at exactly 0.00. It differs from the level repayment by the pennies that rounding moved along the way (£1,114.35 instead of £1,111.66 for the example above).
- **Checks.** Every row is checked to add up, and the schedule to end at 0.00. A failure raises `CalculationError`, which would mean a bug in the library (see [Exceptions](exceptions.md)).
- **Loans that rounding would overpay.** Rounding the repayment up to the penny overpays by up to half a penny a month, and interest compounds that overpayment. For ordinary loans it only changes the last repayment by a few pounds, but for a small loan at a high rate over a long term it can repay the loan before the last repayment. For example, £1.50 over 300 repayments at 0% is 1p a month, which clears it by month 150. In that case `build_schedule()` raises `InvalidInputError` asking for fewer repayments or a larger principal.

## What comes back

`build_schedule()` returns an `AmortizationSchedule`. It behaves like a read-only sequence of rows:

| Use | Gives |
|---|---|
| `len(schedule)` | The number of repayments, e.g. 300 |
| `schedule[0]`, `schedule[-1]` | The first and last repayments |
| `for row in schedule:` | Each repayment in order |
| `schedule.repayments` | All repayments, as a tuple |

It also has `total_interest`, `total_repaid`, `loan_id`, `scenario_label`, and `builder`, the `ScheduleBuilder` that produced it. Building twice from the same builder gives equal schedules.

Each row is a `ScheduledRepayment`:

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

Builders, schedules and rows are all immutable.
