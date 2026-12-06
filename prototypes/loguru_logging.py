"""Prototype: INFO log of a loan's inputs each time ``build_schedule()`` runs, using loguru.

Run from the repository root, without changing pyproject.toml or uv.lock:

    uv run --with loguru python prototypes/loguru_logging.py
"""

from datetime import date
from decimal import Decimal

from loanschedule import ScheduleBuilder

builder = ScheduleBuilder(
    original_principal=Decimal("200000.00"),
    annual_rate=Decimal("0.045"),
    number_of_repayments=300,
    start_date=date(2027, 1, 1),
    loan_id="LOAN-001",
)
schedule = builder.build_schedule()
what_if = builder.replace(annual_rate=Decimal("0.065"), scenario_label="rates +2%").build_schedule()

print(f"Built {len(schedule)} repayments; total interest {schedule.total_interest}")
print(f"What-if total interest {what_if.total_interest}")
