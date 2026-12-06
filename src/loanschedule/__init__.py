"""Extensible loan amortization schedule generator.

With pluggable amortization strategy, interest rate path or day count convention.

The library is under active development. The first release is 0.1.
"""

from loanschedule.exceptions import (
    CalculationError,
    InvalidInputError,
    LoanScheduleError,
)
from loanschedule.schedule import (
    AmortizationSchedule,
    RepaymentFrequency,
    ScheduleBuilder,
    ScheduledRepayment,
)

__version__ = "0.1.0"

__all__ = [
    "AmortizationSchedule",
    "CalculationError",
    "InvalidInputError",
    "LoanScheduleError",
    "RepaymentFrequency",
    "ScheduleBuilder",
    "ScheduledRepayment",
]
