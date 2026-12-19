"""Quickstart: build a loan's repayment schedule, summarise it, and lay it out as columns.

Run it from the repository root:  uv run python examples/01_quickstart.py
"""

from datetime import date
from decimal import Decimal

from loanschedule import Loan, build_schedule, to_columns, total_interest, total_repaid

schedule = build_schedule(
    Loan(
        original_principal=Decimal("200_000.00"),
        annual_rate=Decimal("0.045"),
        number_of_repayments=300,
        start_date=date(2027, 1, 1),
    )
)

first, last = schedule.repayments[0], schedule.repayments[-1]
print(f"Monthly repayment: £{first.amount:,}")
print(
    f"First repayment:   £{first.interest_paid:,} interest, £{first.principal_repaid:,} principal"
)
print(f"Last repayment:    £{last.amount:,}, due {last.due_date}")
print(f"Total interest:    £{total_interest(schedule):,}")
print(f"Total repaid:      £{total_repaid(schedule):,}")

columns = to_columns(schedule)  # ready for pl.DataFrame(columns) or pd.DataFrame(columns)
print(f"As columns:        {len(columns)} columns of {len(columns['amount'])} rows")
