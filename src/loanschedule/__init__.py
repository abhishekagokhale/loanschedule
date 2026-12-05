"""Extensible loan amortization schedule generator.

With pluggable amortization strategy, interest rate path or day count convention.

The library is under active development. The first release is 0.1.
"""

from loanschedule.exceptions import (
    CalculationError,
    ComponentError,
    InvalidInputError,
    LoanScheduleError,
)

__version__ = "0.1.0"

__all__ = [
    "CalculationError",
    "ComponentError",
    "InvalidInputError",
    "LoanScheduleError",
]
