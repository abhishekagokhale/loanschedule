# 09. Immutable records and functions as the public interface

## Context
- Users need to describe a loan and get its repayment schedule.
- They also need to check what they asked for before building: inputs and defaults, due dates, maturity, term.
- What-if analysis means building many variations of one loan, and batch runs mean building many loans.
- Later releases let users plug in their own rate paths, interest conventions and repayment strategies.
- The calculation will keep changing as loan types are added, so it shouldn't be part of the public interface.

## Decision
- Data is held in frozen, keyword-only dataclasses: `Loan` (the inputs, checked when created), `Schedule` (the loan and its repayments) and `Repayment` (one repayment period).
- Behaviour lives in plain functions that take a record and return a new value: `build_schedule(loan)`, `due_dates(loan)`, `maturity_date(loan)`, `term_years(loan)`, `total_interest(schedule)`, `total_repaid(schedule)`.
- What-ifs use `dataclasses.replace(loan, ...)`, which checks the copy like a new loan.
- The calculation lives in `loanschedule.internal` and is not exported. It receives a function that makes each row, so internal code never imports public classes.
- Plug-in points in later releases take plain functions rather than protocol classes.

## Alternatives considered
- **A builder class with methods (`ScheduleBuilder.build_schedule()`):** discoverable through autocomplete, but it ties behaviour to one class, and every new way of describing or summarising a loan grows that class.
- **A single `build_schedule(...)` function with all inputs as arguments:** nothing to inspect before building, and what-ifs repeat the full argument list.
- **No classes at all (rows as tuples or dicts):** loses named fields, type checking, a readable `repr` and immutability.

## Consequences
- Every record prints all its fields, compares with `==`, and can't be changed after it's created.
- Functions compose naturally: `map(build_schedule, loans)` builds a batch, and `schedule.repayments` is an ordinary tuple, so slicing and iteration work without extra code.
- Every schedule records the exact loan that produced it.
- New optional inputs can be added with defaults without breaking existing code. New summaries are new functions, not changes to existing classes.
- Users import the functions they need, rather than finding them through autocomplete on an object.
