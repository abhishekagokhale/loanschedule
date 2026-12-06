# 09. `ScheduleBuilder` as the single, inspectable entry point

## Context
- Users need to describe a loan and get its repayment schedule, ideally in one statement.
- They also need to check what they asked for before building: inputs and defaults, due dates, maturity, term.
- What-if analysis means building many variations of one loan.
- The calculation itself will keep changing as loan types are added, so it shouldn't be part of the public interface.

## Decision
- One public entry point: `ScheduleBuilder`, a frozen, keyword-only dataclass holding the loan's inputs, validated when created.
- `build_schedule()` returns an `AmortizationSchedule`; `replace(**changes)` returns a validated copy for what-ifs.
- The calculation lives in `loanschedule.internal` and is not exported.
- The schedule keeps a reference to its builder (`schedule.builder`).

## Alternatives considered
- **A `build_schedule(...)` function:** shortest to call, but there's nothing to inspect before building, and what-ifs need the full argument list repeated.
- **A class method such as `AmortizationSchedule.generate(...)`:** mixes the inputs with the results, so the result class grows with every new input.
- **A public calculation engine class:** exposes internals that change often, making them hard to change later.

## Consequences
- The generated `repr` shows every input, including defaults, and builders compare with `==`.
- What-ifs are one call: `builder.replace(annual_rate=...)`.
- Every schedule can be traced back to the exact inputs that produced it.
- New optional inputs can be added with defaults without breaking existing code.
- Building is two steps (create, then build), although it reads as one chained statement.
