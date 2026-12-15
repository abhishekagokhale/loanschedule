"""Tests for ``Loan`` and the functions that describe a loan before building its schedule.

The parametrised tables double as a reference for input checks and due dates.
"""

import dataclasses
import re
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, cast

import pytest

from loanschedule import (
    InvalidInputError,
    Loan,
    RepaymentFrequency,
    build_schedule,
    due_dates,
    maturity_date,
    term_years,
)

MORTGAGE: dict[str, Any] = {
    "original_principal": Decimal("200000.00"),
    "annual_rate": Decimal("0.045"),
    "number_of_repayments": 300,
    "start_date": date(2027, 1, 1),
}
"""A 25-year £200,000 repayment mortgage at 4.5%."""


def mortgage_with(**changes: Any) -> Loan:
    """Return :data:`MORTGAGE` as a ``Loan``, with some inputs changed."""
    return Loan(**(MORTGAGE | changes))


@pytest.mark.parametrize(
    ("changes", "expected_message"),
    [
        (
            {"original_principal": 200000.0},
            "original_principal must be a Decimal, but received 200000.0 (float). Floats can't "
            'represent most decimal amounts exactly. Use Decimal("200000.0") instead.',
        ),
        (
            {"original_principal": Decimal("-1.00")},
            "original_principal must be greater than 0, but received Decimal('-1.00'). "
            'Use the amount borrowed, such as Decimal("200000.00").',
        ),
        (
            {"annual_rate": Decimal("-0.01")},
            "annual_rate must be 0 or more, but received Decimal('-0.01'). "
            'Use a yearly rate as a fraction, such as Decimal("0.045") for 4.5%.',
        ),
        (
            {"annual_rate": Decimal("0.04500000001")},
            "annual_rate must have at most 10 decimal places, but received "
            "Decimal('0.04500000001'), which has 11. Round it first, for example with "
            '.quantize(Decimal("1E-10")).',
        ),
        (
            {"number_of_repayments": 0},
            "number_of_repayments must be 1 or more, but received 0. "
            "Use, for example, 300 for 25 years of monthly repayments.",
        ),
        (
            {"number_of_repayments": 300.0},
            "number_of_repayments must be a whole number (int), but received 300.0 (float). "
            "Use, for example, 300 for 25 years of monthly repayments.",
        ),
        (
            {"number_of_repayments": True},
            "number_of_repayments must be a whole number (int), but received True (bool). "
            "Use, for example, 300 for 25 years of monthly repayments.",
        ),
        (
            {"start_date": "2027-01-01"},
            "start_date must be a date, but received '2027-01-01' (str). "
            "Use date(2027, 1, 1) instead.",
        ),
        (
            {"start_date": datetime(2027, 1, 1, 9, 30)},
            "start_date must be a date, but received datetime.datetime(2027, 1, 1, 9, 30) "
            "(datetime). Use date(2027, 1, 1) instead.",
        ),
        (
            {"start_date": "01/01/2027"},
            "start_date must be a date, but received '01/01/2027' (str). "
            "Use a date such as date(2027, 1, 1).",
        ),
        (
            {"start_date": None},
            "start_date must be a date, but received None (NoneType). "
            "Use a date such as date(2027, 1, 1).",
        ),
        (
            {"repayment_frequency": "monthly"},
            "repayment_frequency must be a RepaymentFrequency, but received 'monthly' (str). "
            "Use, for example, RepaymentFrequency.MONTHLY.",
        ),
        (
            {"loan_id": 1001},
            "loan_id must be text (str) or None, but received 1001 (int). "
            'Use, for example, "LOAN-001".',
        ),
        (
            {"scenario_label": None},
            "scenario_label must be text (str), but received None (NoneType). "
            'Use, for example, "contractual".',
        ),
        (
            {"rounding_mode": "HALF_UP"},
            "rounding_mode must be one of the decimal module's rounding modes, but received "
            "'HALF_UP'. Use, for example, decimal.ROUND_HALF_UP.",
        ),
    ],
)
def test_invalid_input_is_refused_when_the_loan_is_created(
    changes: dict[str, Any], expected_message: str
) -> None:
    """Each invalid input raises ``InvalidInputError`` naming the argument, value and fix.

    Why: Errors surface where the mistake was made, so an invalid ``Loan`` can never exist.
    What-ifs made with ``dataclasses.replace`` are checked the same way.
    """
    with pytest.raises(InvalidInputError, match=f"^{re.escape(expected_message)}$"):
        mortgage_with(**changes)
    with pytest.raises(InvalidInputError, match=f"^{re.escape(expected_message)}$"):
        dataclasses.replace(mortgage_with(), **changes)


@pytest.mark.parametrize(
    "changes",
    [
        {"annual_rate": Decimal("0")},
        {"annual_rate": Decimal("0.0450000000000")},
        {"annual_rate": Decimal("0.0123456789")},
        {"number_of_repayments": 1},
        {"loan_id": "LOAN-001", "scenario_label": "rates +2%"},
    ],
)
def test_boundary_inputs_are_accepted(changes: dict[str, Any]) -> None:
    """Inputs at the edge of what's allowed give a full schedule.

    Why: Shows where each limit sits: a 0% rate, trailing zeros beyond 10 decimal places,
    exactly 10 decimal places, and a single repayment are all valid.
    """
    loan = mortgage_with(**changes)
    assert len(build_schedule(loan).repayments) == loan.number_of_repayments


def test_arguments_must_be_named() -> None:
    """Passing a loan's inputs by position raises ``TypeError``.

    Why: Principal, rate and number of repayments are easy to swap by mistake.
    """
    with pytest.raises(TypeError, match="positional"):
        cast(Any, Loan)(Decimal("200000.00"), Decimal("0.045"), 300, date(2027, 1, 1))


def test_loan_shows_every_input_including_defaults() -> None:
    """A loan's ``repr`` lists every input, including the defaults not passed.

    Why: Users inspect a loan before building, e.g. to confirm the rounding mode.
    """
    assert repr(mortgage_with()) == (
        "Loan(original_principal=Decimal('200000.00'), "
        "annual_rate=Decimal('0.045'), number_of_repayments=300, "
        "start_date=datetime.date(2027, 1, 1), "
        "repayment_frequency=<RepaymentFrequency.MONTHLY: 12>, loan_id=None, "
        "scenario_label='contractual', rounding_mode='ROUND_HALF_UP')"
    )
    assert mortgage_with().rounding_mode == ROUND_HALF_UP


def test_what_if_changes_only_the_named_inputs() -> None:
    """``dataclasses.replace`` gives a new loan with the named inputs changed and the rest kept.

    Why: What-if scenarios must differ from the base loan only where intended.
    """
    base = mortgage_with()
    what_if = dataclasses.replace(base, annual_rate=Decimal("0.065"), scenario_label="rates +2%")
    assert what_if == mortgage_with(annual_rate=Decimal("0.065"), scenario_label="rates +2%")
    assert base.annual_rate == Decimal("0.045")


@pytest.mark.parametrize(
    ("start_date", "expected_due_dates"),
    [
        (date(2027, 1, 1), [date(2027, 2, 1), date(2027, 3, 1), date(2027, 4, 1)]),
        (date(2027, 1, 31), [date(2027, 2, 28), date(2027, 3, 31), date(2027, 4, 30)]),
        (date(2027, 1, 30), [date(2027, 2, 28), date(2027, 3, 30), date(2027, 4, 30)]),
        (date(2028, 1, 31), [date(2028, 2, 29), date(2028, 3, 31), date(2028, 4, 30)]),
        (date(2028, 2, 29), [date(2028, 3, 29), date(2028, 4, 29), date(2028, 5, 29)]),
        (date(2027, 11, 30), [date(2027, 12, 30), date(2028, 1, 30), date(2028, 2, 29)]),
    ],
)
def test_due_dates_keep_the_start_day_and_clamp_to_month_end(
    start_date: date, expected_due_dates: list[date]
) -> None:
    """Due dates fall on the start date's day each month, or the last day of a shorter month.

    Why: Loans starting on the 29th to 31st are common. The day must return after February
    rather than drifting to the 28th for the rest of the loan. The schedule uses the same dates.
    """
    loan = mortgage_with(start_date=start_date, number_of_repayments=3)
    assert list(due_dates(loan)) == expected_due_dates
    assert [row.due_date for row in build_schedule(loan).repayments] == expected_due_dates


def test_a_loan_is_described_before_it_is_built() -> None:
    """A 300-repayment monthly loan has a 25-year term and matures on its last due date.

    Why: Users check these before building, and ``maturity_date`` must agree with the schedule.
    """
    loan = mortgage_with()
    assert loan.repayment_frequency is RepaymentFrequency.MONTHLY
    assert term_years(loan) == Decimal("25")
    assert maturity_date(loan) == date(2052, 1, 1)
    assert maturity_date(loan) == build_schedule(loan).repayments[-1].due_date
