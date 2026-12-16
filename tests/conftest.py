"""Fixtures shared by every test module.

pytest makes the fixtures here available to all tests without importing them: a test asks for
one by naming it as a parameter.
"""

from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from loanschedule import Loan


@pytest.fixture(scope="session")
def mortgage_inputs() -> dict[str, Any]:
    """The inputs of the known-answer loan: a 25-year £200,000 repayment mortgage at 4.5%."""
    return {
        "original_principal": Decimal("200_000.00"),
        "annual_rate": Decimal("0.045"),
        "number_of_repayments": 300,
        "start_date": date(2027, 1, 1),
    }


@pytest.fixture(scope="session")
def mortgage_with(mortgage_inputs: dict[str, Any]) -> Callable[..., Loan]:
    """Return a function that builds the known-answer loan, with any inputs changed.

    ``mortgage_with()`` is the loan itself; ``mortgage_with(annual_rate=Decimal("0.065"))`` is a
    variation. Session-scoped, because it returns a pure function, so Hypothesis tests can use it.
    """

    def make_mortgage(**changes: Any) -> Loan:
        return Loan(**(mortgage_inputs | changes))

    return make_mortgage
