# 08. One base exception with specific subclasses

## Context
- Users need to tell library problems apart from ordinary Python bugs, and to handle them in one place.
- Problems fall into groups with different fixes, starting with bad inputs and failures of the library's own checks.

## Decision
- Exceptions live in **`loanschedule.exceptions`** (exported from `loanschedule` too). The module is named `exceptions`, not `errors`, because it can hold warnings as well as errors, and because NumPy, Polars, scikit-learn and requests use the same name.
- `LoanScheduleError` is the base of everything raised on purpose.
- Subclasses:
  - `InvalidInputError` (also a `ValueError`): bad inputs, raised before calculating.
  - `CalculationError`: an internal consistency check failed, indicating a library bug.
- Messages state **what was expected, the value actually received, and the fix**, and name the argument; extra context (such as the repayment number) goes in notes via `add_note()`.
- Tests match each message in full with `pytest.raises(..., match=...)`, so the received value and the fix are checked, not just the exception type.

## Alternatives considered
- **Built-in exceptions only (`ValueError`, `TypeError`):** can't be told apart from bugs elsewhere.
- **A fine-grained hierarchy (one class per check):** more to learn, with no extra benefit for handling; the message already says what went wrong.

## Consequences
- `except LoanScheduleError` catches every deliberate library error; `except ValueError` still catches bad inputs.
- Notes rely on Python 3.11's `add_note()` (decision record 01).
- New error classes are added only when users would need to handle them differently.
