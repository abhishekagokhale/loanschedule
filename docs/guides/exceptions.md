# Exceptions

What loanschedule's exceptions mean and what to do about each. They are defined in `loanschedule.exceptions` and can all be imported directly from `loanschedule`.

## One base class

- Everything the library raises on purpose derives from **`LoanScheduleError`**. Catch it to handle any library problem:
  ```python
  from loanschedule import LoanScheduleError

  try:
      ...  # build a schedule
  except LoanScheduleError as error:
      print(f"Could not build the schedule: {error}")
  ```
- Other exceptions, such as a `TypeError` from a bug in your own code, are not caught by this, so real bugs aren't hidden.

## The exceptions

| Exception | Raised when | What to do |
|---|---|---|
| `InvalidInputError` | An input is the wrong type, out of range, or not a valid amount. Raised when the `Loan` is created. Also raised, rarely, by `build_schedule` when rounding the repayment to the penny would repay the loan early (see [Building a schedule](building-a-schedule.md)). | Read the message: it names the argument and shows the fix, e.g. `Use Decimal("0.045") instead.` |
| `CalculationError` | One of the library's own consistency checks failed, e.g. a row doesn't balance, or the closing balance of the last repayment isn't what the loan's terms require. | This points to a bug in loanschedule, not your inputs. Please [open an issue](https://github.com/abhishekagokhale/loanschedule/issues) with the inputs used. |

- **`InvalidInputError` is also a `ValueError`,** so existing `except ValueError` handlers keep working.

## What every message tells you

- **What was expected,** for example "must be a Decimal".
- **What was actually received,** for example `0.045 (float)`, so you can see the value without a debugger.
- **How to fix it,** for example `Use Decimal("0.045") instead.`

## Extra context

- Errors can carry extra details as **notes**, shown under the message in tracebacks, for example which repayment was being calculated.
- In code, the notes are available as `error.__notes__`.

## Why

See decision record [08](../design_decisions/08-exception-hierarchy.md).
