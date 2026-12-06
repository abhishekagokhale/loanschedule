# 0008. One base exception with three specific exceptions

- **Status:** Accepted
- **Date:** 2026-12-05
- **Issue:** #3

## Context
- Users need to tell library problems apart from ordinary Python bugs, and to handle them in one place.
- Problems fall into three groups with different fixes: bad inputs, misbehaving components (often user-written), and failures of the library's own checks.

## Decision
- Exceptions live in **`loanschedule.exceptions`** (exported from `loanschedule` too). The module is named `exceptions`, not `errors`, because it will also hold warnings, and because NumPy, Polars, scikit-learn and requests use the same name.
- `LoanScheduleError` is the base of everything raised on purpose.
- Three subclasses:
  - `InvalidInputError` (also a `ValueError`): bad inputs, raised before calculating.
  - `ComponentError`: a component broke its contract; the original exception is chained as `__cause__`.
  - `CalculationError`: an internal consistency check failed, indicating a library bug.
- Messages state **what was expected, the value actually received, and the fix**, and name the argument or component; extra context (component name, repayment number) goes in notes via `add_note()`.
- Tests match each message in full with `pytest.raises(..., match=...)`, so the received value and the fix are checked, not just the exception type.

## Alternatives considered
- **Built-in exceptions only (`ValueError`, `TypeError`):** can't be told apart from bugs elsewhere.
- **A fine-grained hierarchy (one class per check):** more to learn, with no extra benefit for handling; the message already says what went wrong.

## Consequences
- `except LoanScheduleError` catches every deliberate library error; `except ValueError` still catches bad inputs.
- Notes rely on Python 3.11's `add_note()` (decision record 0001).
- New error classes are added only when users would need to handle them differently.
