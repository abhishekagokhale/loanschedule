# 11. Recalculate the equal repayment only when the rate changes

## Context
- An annuity's equal repayment is solved from the balance, the rate and the number of repayments. If the rate changes during the loan, a repayment solved at the start no longer clears the loan by its last repayment.
- Every solved repayment is rounded to the penny, so each solve introduces up to half a penny of rounding.
- UK lenders recalculate a repayment mortgage's monthly payment when its rate changes (for example, when a fixed rate ends), over the remaining term, and keep it level until the rate changes again.

## Decision
- The calculation takes a yearly rate for each repayment.
- Where a repayment's rate differs from the previous repayment's, the equal repayment is solved again from the balance at that point, the new rate and the repayments left. It is never solved at any other time. With one rate for every repayment, it is solved once, at the start, as before.
- Rates are compared by value, so `Decimal("0.045")` and `Decimal("0.0450")` are the same rate.
- The last repayment is still the opening balance plus interest, so the schedule ends at exactly 0.00 whatever the rates.

## Alternatives considered
- **Solve again every repayment:** gives the same repayment in exact arithmetic, but re-rounding each month makes it drift by pennies while the rate holds, so repayments that should be level aren't.
- **Never solve again (keep the first repayment):** matches some products, but with a higher later rate the loan isn't repaid by the end and leaves a large final repayment, and with a lower one rounding can repay it early.
- **Solve again on a fixed timetable (for example yearly):** matches some products' reviews, but not rate changes that fall between reviews, and not how most UK mortgages behave.

## Consequences
- Repayments are level within each rate, and change only where the rate does, so they match how lenders state them.
- A schedule's repayments can be predicted from its rates alone: the number of solves equals the number of rate changes plus one.
- A schedule can still be refused when rounding a solved repayment up would repay the loan before its last repayment. The error names the repayment and rate that set that repayment.
