# 08. One base exception with specific subclasses

## Context
- Users need to tell library problems apart from ordinary Python bugs, and to handle them in one place.
- Problems fall into groups with different fixes, starting with bad inputs and failures of the library's own checks.

## Decision
- Exceptions live in **`loanschedule.exceptions`** (exported from `loanschedule` too). The module is named `exceptions`, not `errors`, because it can hold warnings as well as errors, and because NumPy, Polars, scikit-learn and requests use the same name.
- `LoanScheduleError` is the base of everything raised on purpose, and the **only parent** of every other library exception.
- Subclasses:
  - `InvalidInputError`: bad inputs, raised when a `Loan` is created, or by `build_schedule` when it's given something other than a `Loan` or a loan that rounding would overpay.
  - `CalculationError`: an internal consistency check failed, indicating a library bug.
- Messages state **what was expected, the value actually received, and the fix**, and name the argument; extra context (such as the repayment number) goes in notes via `add_note()`.
- Tests match each message in full with `pytest.raises(..., match=...)`, so the received value and the fix are checked, not just the exception type.

## Alternatives considered
- **Built-in exceptions only (`ValueError`, `TypeError`):** can't be told apart from bugs elsewhere.
- **A fine-grained hierarchy (one class per check):** more to learn, with no extra benefit for handling; the message already says what went wrong.
- **Also subclassing a built-in, e.g. `InvalidInputError(LoanScheduleError, ValueError)`:** lets existing `except ValueError` handlers catch bad inputs, but blurs the line between library errors and Python's own, and gives each exception two parents to reason about.

## Consequences
- `except LoanScheduleError` catches every deliberate library error, and nothing else. `except ValueError` doesn't catch library errors.
- Notes rely on Python 3.11's `add_note()` (decision record 01).
- New error classes are added only when users would need to handle them differently.
