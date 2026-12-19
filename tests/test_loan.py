"""Tests for ``Loan`` and the functions that describe a loan before building its schedule.

Each invalid-input test covers one field. Its table lists the values that field refuses and
the exact message each one gives, so it doubles as a reference for those messages.
"""

import dataclasses
import re
from collections.abc import Callable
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

MakeMortgage = Callable[..., Loan]
"""The type of the ``mortgage_with`` fixture from ``conftest.py``."""


def exactly(message: str) -> str:
    """Return a ``pytest.raises`` pattern that matches ``message`` exactly and nothing else."""
    return f"^{re.escape(message)}$"


@pytest.mark.parametrize(
    ("value", "expected_message"),
    [
        (
            200_000.0,
            "original_principal must be a Decimal, but received 200000.0 (float). Floats can't "
            'represent most decimal amounts exactly. Use Decimal("200000.0") instead.',
        ),
        (
            Decimal("-1.00"),
            "original_principal must be greater than 0, but received Decimal('-1.00'). "
            'Use the amount borrowed, such as Decimal("200_000.00").',
        ),
    ],
)
def test_invalid_loan_term_original_principal_errors_as_expected(
    mortgage_with: MakeMortgage, value: object, expected_message: str
) -> None:
    """A principal that isn't a positive ``Decimal`` is refused, naming the value and the fix.

    Why: A float can't hold most pound amounts exactly, and a loan of zero or less isn't a loan.
    """
    with pytest.raises(InvalidInputError, match=exactly(expected_message)):
        mortgage_with(original_principal=value)


@pytest.mark.parametrize(
    ("value", "expected_message"),
    [
        (
            Decimal("-0.01"),
            "annual_rate must be 0 or more, but received Decimal('-0.01'). "
            'Use a yearly rate as a fraction, such as Decimal("0.045") for 4.5%.',
        ),
        (
            Decimal("0.04500000001"),
            "annual_rate must have at most 10 decimal places, but received "
            "Decimal('0.04500000001'), which has 11. Round it first, for example with "
            '.quantize(Decimal("1E-10")).',
        ),
    ],
)
def test_invalid_loan_term_annual_rate_errors_as_expected(
    mortgage_with: MakeMortgage, value: object, expected_message: str
) -> None:
    """A negative rate, or one with more than 10 decimal places, is refused.

    Why: Rates are stored with exactly 10 decimal places, so more would be silently lost.
    """
    with pytest.raises(InvalidInputError, match=exactly(expected_message)):
        mortgage_with(annual_rate=value)


@pytest.mark.parametrize(
    ("value", "expected_message"),
    [
        (
            0,
            "number_of_repayments must be 1 or more, but received 0. "
            "Use, for example, 300 for 25 years of monthly repayments.",
        ),
        (
            300.0,
            "number_of_repayments must be a whole number (int), but received 300.0 (float). "
            "Use, for example, 300 for 25 years of monthly repayments.",
        ),
        (
            True,
            "number_of_repayments must be a whole number (int), but received True (bool). "
            "Use, for example, 300 for 25 years of monthly repayments.",
        ),
    ],
)
def test_invalid_loan_term_number_of_repayments_errors_as_expected(
    mortgage_with: MakeMortgage, value: object, expected_message: str
) -> None:
    """A number of repayments that isn't a whole number of 1 or more is refused.

    Why: ``True`` is technically an ``int`` in Python, so it needs refusing explicitly.
    """
    with pytest.raises(InvalidInputError, match=exactly(expected_message)):
        mortgage_with(number_of_repayments=value)


@pytest.mark.parametrize(
    ("value", "expected_message"),
    [
        (
            "2027-01-01",
            "start_date must be a date, but received '2027-01-01' (str). "
            "Use date(2027, 1, 1) instead.",
        ),
        (
            datetime(2027, 1, 1, 9, 30),
            "start_date must be a date, but received datetime.datetime(2027, 1, 1, 9, 30) "
            "(datetime). Use date(2027, 1, 1) instead.",
        ),
        (
            "01/01/2027",
            "start_date must be a date, but received '01/01/2027' (str). "
            "Use a date such as date(2027, 1, 1).",
        ),
        (
            None,
            "start_date must be a date, but received None (NoneType). "
            "Use a date such as date(2027, 1, 1).",
        ),
    ],
)
def test_invalid_loan_term_start_date_errors_as_expected(
    mortgage_with: MakeMortgage, value: object, expected_message: str
) -> None:
    """A start date that isn't a ``date`` is refused, suggesting the date when one can be read.

    Why: A ``datetime``'s time of day would be silently ignored, and an ISO-format string is a
    common mistake whose fix the message can spell out.
    """
    with pytest.raises(InvalidInputError, match=exactly(expected_message)):
        mortgage_with(start_date=value)


@pytest.mark.parametrize(
    ("value", "expected_message"),
    [
        (
            "monthly",
            "repayment_frequency must be a RepaymentFrequency, but received 'monthly' (str). "
            "Use, for example, RepaymentFrequency.MONTHLY.",
        ),
    ],
)
def test_invalid_loan_term_repayment_frequency_errors_as_expected(
    mortgage_with: MakeMortgage, value: object, expected_message: str
) -> None:
    """A repayment frequency given as text instead of a ``RepaymentFrequency`` is refused.

    Why: Text such as ``"monthly"`` looks right but can't carry the number of repayments a year.
    """
    with pytest.raises(InvalidInputError, match=exactly(expected_message)):
        mortgage_with(repayment_frequency=value)


@pytest.mark.parametrize(
    ("value", "expected_message"),
    [
        (
            1_001,
            "loan_id must be text (str) or None, but received 1001 (int). "
            'Use, for example, "LOAN-001".',
        ),
    ],
)
def test_invalid_loan_term_loan_id_errors_as_expected(
    mortgage_with: MakeMortgage, value: object, expected_message: str
) -> None:
    """A loan identifier that's a number instead of text is refused.

    Why: Identifiers often look numeric, but leading zeros and fixed widths only survive as text.
    """
    with pytest.raises(InvalidInputError, match=exactly(expected_message)):
        mortgage_with(loan_id=value)


@pytest.mark.parametrize(
    ("value", "expected_message"),
    [
        (
            None,
            "scenario_label must be text (str), but received None (NoneType). "
            'Use, for example, "contractual".',
        ),
    ],
)
def test_invalid_loan_term_scenario_label_errors_as_expected(
    mortgage_with: MakeMortgage, value: object, expected_message: str
) -> None:
    """A scenario label of ``None`` is refused: every schedule has a label.

    Why: Labels tell what-if schedules apart when they're compared or exported together.
    """
    with pytest.raises(InvalidInputError, match=exactly(expected_message)):
        mortgage_with(scenario_label=value)


@pytest.mark.parametrize(
    ("value", "expected_message"),
    [
        (
            "HALF_UP",
            "rounding_mode must be one of the decimal module's rounding modes, but received "
            "'HALF_UP'. Use, for example, decimal.ROUND_HALF_UP.",
        ),
    ],
)
def test_invalid_loan_term_rounding_mode_errors_as_expected(
    mortgage_with: MakeMortgage, value: object, expected_message: str
) -> None:
    """A rounding mode that isn't one of the ``decimal`` module's modes is refused.

    Why: A misspelt mode would otherwise only fail later, deep inside the calculation.
    """
    with pytest.raises(InvalidInputError, match=exactly(expected_message)):
        mortgage_with(rounding_mode=value)


@pytest.mark.parametrize(
    "changes",
    [
        {"annual_rate": Decimal("0")},  # the lowest rate allowed: interest-free
        {"annual_rate": Decimal("0.0450000000000")},  # trailing zeros beyond 10 places don't count
        {"annual_rate": Decimal("0.0123456789")},  # exactly 10 decimal places, the most allowed
        {"number_of_repayments": 1},  # the fewest repayments allowed: repaid in one go
        {"loan_id": "LOAN-001", "scenario_label": "rates +2%"},  # optional text fields filled in
    ],
)
def test_boundary_inputs_are_accepted(mortgage_with: MakeMortgage, changes: dict[str, Any]) -> None:
    """Inputs at the edge of what's allowed give a full schedule.

    Why: Shows where each limit sits, next to the refused values in the tests above.
    """
    loan = mortgage_with(**changes)
    assert len(build_schedule(loan).repayments) == loan.number_of_repayments


def test_arguments_must_be_named(mortgage_inputs: dict[str, Any]) -> None:
    """Passing a loan's inputs by position raises ``TypeError``.

    Why: An early warning if keyword-only arguments are ever removed. Principal, rate and number
    of repayments are easy to swap by mistake when passed by position.
    """
    with pytest.raises(TypeError, match="positional"):
        cast(Any, Loan)(*mortgage_inputs.values())


def test_loan_shows_every_input_including_defaults(mortgage_with: MakeMortgage) -> None:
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


def test_what_if_changes_only_the_named_inputs(mortgage_with: MakeMortgage) -> None:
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
    mortgage_with: MakeMortgage, start_date: date, expected_due_dates: list[date]
) -> None:
    """Due dates fall on the start date's day each month, or the last day of a shorter month.

    Why: Loans starting on the 29th to 31st are common. The day must return after February
    rather than drifting to the 28th for the rest of the loan. The schedule uses the same dates.
    """
    loan = mortgage_with(start_date=start_date, number_of_repayments=3)
    assert list(due_dates(loan)) == expected_due_dates
    assert [repayment.due_date for repayment in build_schedule(loan).repayments] == (
        expected_due_dates
    )


def test_a_loan_is_described_before_it_is_built(mortgage_with: MakeMortgage) -> None:
    """A 300-repayment monthly loan has a 25-year term and matures on its last due date.

    Why: Users check these before building, and ``maturity_date`` must agree with the schedule.
    """
    loan = mortgage_with()
    assert loan.repayment_frequency is RepaymentFrequency.MONTHLY
    assert term_years(loan) == Decimal("25")
    assert maturity_date(loan) == date(2052, 1, 1)
    assert maturity_date(loan) == build_schedule(loan).repayments[-1].due_date
