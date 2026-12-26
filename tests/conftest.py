"""Fixtures shared by every test module.

pytest makes the fixtures here available to all tests without importing them: a test asks for
one by naming it as a parameter.
"""

from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from loanschedule import Loan, Schedule, build_schedule, to_columns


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


@pytest.fixture(scope="session")
def expected_columns() -> dict[str, str]:
    """The documented columns of ``to_columns``, in order, each with the kind of value it holds.

    Written out by hand on purpose, not read from ``loanschedule.internal.column_schema``: the
    column list is a promise to users, so a test reading it from the code would agree with any
    mistake there. Changing a column takes an edit here and one in the library.

    Kinds: ``text`` (``str``, or ``None`` for a missing ``loan_id``), ``count`` (``int``),
    ``date``, ``money`` (``Decimal``, 2 decimal places) and ``rate`` (``Decimal``, 10 places).
    """
    return {
        "loan_id": "text",
        "scenario_label": "text",
        "repayment_number": "count",
        "accrual_start": "date",
        "due_date": "date",
        "accrual_days": "count",
        "opening_balance": "money",
        "annual_rate": "rate",
        "amount": "money",
        "interest_paid": "money",
        "interest_capitalised": "money",
        "principal_repaid": "money",
        "closing_balance": "money",
        "original_principal": "money",
        "currency": "text",
    }


@pytest.fixture(scope="module")
def mortgage_schedule(mortgage_with: Callable[..., Loan]) -> Schedule:
    """The known-answer mortgage's schedule, with a ``loan_id`` and ``scenario_label`` filled in.

    Module-scoped: the schedule is immutable, so its 300 repayments are built once per test file.
    """
    return build_schedule(mortgage_with(loan_id="LOAN-001", scenario_label="rates +2%"))


@pytest.fixture(scope="module")
def mortgage_columns(mortgage_schedule: Schedule) -> dict[str, list[object]]:
    """``to_columns`` of ``mortgage_schedule``. Don't change the lists: other tests share them."""
    return to_columns(mortgage_schedule)
