# Errors and warnings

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
| `InvalidInputError` | An input is the wrong type, out of range, or not a valid amount. Raised before any calculation. | Read the message: it names the argument and shows the fix, e.g. `Use Decimal("0.045") instead.` |
| `ComponentError` | A component (rate path, interest convention or amortization strategy) is the wrong kind of object, returns a bad value, or raises an exception. | Check the named component. If it's your own, the original exception is attached as the cause and shown in the traceback. |
| `CalculationError` | One of the library's own consistency checks failed, e.g. a row doesn't balance or the final balance isn't zero. | This points to a bug in loanschedule, not your inputs. Please [open an issue](https://github.com/abhishekagokhale/loanschedule/issues) with the inputs used. |

- **`InvalidInputError` is also a `ValueError`,** so existing `except ValueError` handlers keep working.

## Extra context

- Errors carry extra details as **notes**, shown under the message in tracebacks:
  ```text
  loanschedule.exceptions.ComponentError: MyStrategy.repayment() returned a float; expected Decimal.
  Component: MyStrategy
  Repayment number: 7
  ```
- In code, the notes are available as `error.__notes__`.
- When your own component raises, the original exception is kept as `error.__cause__`, and the traceback shows both.

## Why

See decision record [0008](../design/decisions/0008-exception-hierarchy.md).
