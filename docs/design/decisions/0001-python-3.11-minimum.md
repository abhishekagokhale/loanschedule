# 0001. Support Python 3.11 and later

- **Status:** Accepted
- **Date:** 2026-12-03
- **Issue:** #1

## Context
- The library needs modern typing and error-handling features to keep its public API clear and its error messages helpful.
- Analysts at lenders often run managed Python installs that lag the latest release by a year or two.

## Decision
- Require Python 3.11 or later, and test on 3.11, 3.12 and 3.13.

## Alternatives considered
- **Python 3.10:** wider reach, but lacks `add_note()` on exceptions and exception groups, which the error design relies on for clear, contextual messages.
- **Python 3.12+ only:** slightly nicer typing syntax, but would exclude many corporate environments still on 3.11.

## Consequences
- Exceptions can carry context with `add_note()` (for example, which component failed on which repayment).
- `dataclass(slots=True, kw_only=True)` and modern type syntax (`X | None`, `list[str]`) are available throughout.
- Users on 3.10 or earlier can't install the package; the minimum will move forward as old versions reach end of life.
