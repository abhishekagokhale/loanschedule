"""Loan amortisation schedules in Python.

Fixed-rate monthly annuity loans, exact Decimal money, and DataFrame-ready output.

Start with :class:`Loan` and :func:`build_schedule`. See the README for a quickstart.
"""

from loanschedule.columns import to_columns
from loanschedule.exceptions import (
    CalculationError,
    InvalidInputError,
    LoanScheduleError,
)
from loanschedule.loan import (
    Loan,
    RepaymentFrequency,
    due_dates,
    maturity_date,
    term_years,
)
from loanschedule.schedule import (
    Repayment,
    Schedule,
    build_schedule,
    total_interest,
    total_repaid,
)

__version__ = "0.1.0"

__all__ = [
    "CalculationError",
    "InvalidInputError",
    "Loan",
    "LoanScheduleError",
    "Repayment",
    "RepaymentFrequency",
    "Schedule",
    "build_schedule",
    "due_dates",
    "maturity_date",
    "term_years",
    "to_columns",
    "total_interest",
    "total_repaid",
]
