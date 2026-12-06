# Money and precision

How loanschedule handles amounts of money and interest rates, and what that means for the values you pass in.

## Pass amounts and rates as `Decimal`

- **Every amount and rate must be a `decimal.Decimal`,** written from a string:
  ```python
  from decimal import Decimal

  original_principal = Decimal("250000.00")
  annual_rate = Decimal("0.0450")  # 4.5%, written as a fraction
  ```
- **Floats are refused.** Binary floats can't represent most decimal amounts exactly: `0.1 + 0.2` is `0.30000000000000004`, and `2.675` is stored as `2.67499999…`. Over hundreds of repayments those errors become visible pennies.
- **Ints and strings are refused too,** so every amount is written the same, explicit way. The error message shows the fix:
  ```text
  InvalidInputError: annual_rate must be a Decimal, but received 0.045 (float). Floats can't
  represent most decimal amounts exactly. Use Decimal("0.045") instead.
  ```
- **NaN and Infinity are refused.**
- **Rates are fractions,** not percentages: 4.5% is `Decimal("0.045")`.

## Currency: pounds sterling only in v0.1

- All amounts are in **GBP**, with two decimal places (pounds and pence).
- Other currencies are on the backlog. They mainly differ in their number of decimal places (for example 0 for yen, 3 for some dinars).

## Rounding to the penny

- **Amounts are rounded to the nearest penny, with halves rounded away from zero** (`ROUND_HALF_UP`):

  | Exact amount | Rounded |
  |---|---|
  | £1.005 | £1.01 |
  | £1.004999 | £1.00 |
  | −£1.005 | −£1.01 |
  | £750 | £750.00 |

- This is the rule most UK lenders and statements use, and the one people expect from school arithmetic.
- It differs from Python's default (`ROUND_HALF_EVEN`, "banker's rounding"), which would round £1.005 to £1.00.
- A different rounding mode can be chosen when building a schedule (from issue #4); any of the `decimal` module's modes is accepted.

## Your `decimal` settings don't affect results

- The library runs every calculation in its own fixed decimal context: 28 significant digits for intermediate steps, and errors such as division by zero always raised.
- Changing `decimal.getcontext()` in your own code (for example lowering precision) never changes a schedule.

## Why

See decision record [0007](../design/decisions/0007-decimal-money-gbp-half-up.md).
