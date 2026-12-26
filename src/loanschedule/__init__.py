"""Extensible loan amortization schedule generator.

With pluggable amortization strategy, interest rate path or day count convention.

The library is under active development. The first release is 0.1.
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
