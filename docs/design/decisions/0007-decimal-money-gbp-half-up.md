# 0007. Decimal money, GBP only, rounded half up to the penny

- **Status:** Accepted
- **Date:** 2026-12-05
- **Issue:** #3

## Context
- Schedules must be exact to the penny: lenders reconcile them against statements and systems.
- Binary floats can't represent most decimal amounts exactly, and small errors accumulate over hundreds of repayments.
- Python's `decimal` module uses a global, thread-local context that callers can change, which would silently change results.

## Decision
- **Money and rates are `decimal.Decimal` only.** Floats, ints, strings, NaN and Infinity are refused at the boundary with a message showing the fix.
- **GBP only in v0.1,** with two decimal places.
- **Round to the penny with `ROUND_HALF_UP`** by default (halves away from zero); other `decimal` rounding modes can be chosen.
- **All arithmetic runs in a fixed decimal context** (28 significant digits, `ROUND_HALF_EVEN` for intermediate steps, invalid operations, division by zero and overflow trapped), so the caller's global settings never affect results.
- These helpers live in `loanschedule.internal.money` and are not public API.

## Alternatives considered
- **Floats with rounding at the end:** fast, but not exact, and errors depend on the order of operations.
- **Integer pence throughout:** exact, but awkward for rates and intermediate interest, which need more than two decimal places.
- **Accepting ints and strings and converting them:** convenient, but hides mistakes such as passing `4.5` meaning 4.5%.
- **`ROUND_HALF_EVEN` (Python's default):** statistically unbiased, but not what UK statements and most people expect.

## Consequences
- Users write amounts as `Decimal("…")`, which is slightly more typing but always exact.
- Results are reproducible across machines and unaffected by other code changing `decimal` settings.
- Supporting other currencies later means making the number of decimal places a setting (backlog ticket).
