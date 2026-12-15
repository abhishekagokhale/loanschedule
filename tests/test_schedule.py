"""Tests for building schedules with ``build_schedule`` and summarising them.

The known-answer test compares a whole schedule with figures calculated independently in a
spreadsheet. Input checks and due dates are tested in ``tests/test_loan.py``.
"""

import csv
import dataclasses
import re
from datetime import date
from decimal import ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP, ROUND_UP, Decimal
from pathlib import Path
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

from loanschedule import (
    InvalidInputError,
    Loan,
    build_schedule,
    total_interest,
    total_repaid,
)
from loanschedule.internal.money import ROUNDING_MODES

KNOWN_ANSWERS = Path(__file__).parent / "data" / "known_answers"

MORTGAGE: dict[str, Any] = {
    "original_principal": Decimal("200000.00"),
    "annual_rate": Decimal("0.045"),
    "number_of_repayments": 300,
    "start_date": date(2027, 1, 1),
}
"""A 25-year £200,000 repayment mortgage at 4.5%, the known-answer loan."""


def mortgage_with(**changes: Any) -> Loan:
    """Return :data:`MORTGAGE` as a ``Loan``, with some inputs changed."""
    return Loan(**(MORTGAGE | changes))


def test_schedule_matches_the_known_answer_to_the_penny() -> None:
    """Every field of all 300 rows matches the spreadsheet-calculated known answer.

    Scenario: £200,000 at 4.5% over 300 monthly repayments from 1 January 2027.
    Source: ``tests/data/known_answers/annuity_200k_4.5pct_300m.csv``, exported from the
    workbook beside it, which uses PMT, EDATE and ROUND.

    Why: This is the library's core promise. Totals can match while individual rows are wrong,
    so every row is compared.
    """
    with (KNOWN_ANSWERS / "annuity_200k_4.5pct_300m.csv").open(encoding="utf-8") as file:
        expected = list(csv.DictReader(line for line in file if not line.startswith("#")))
    schedule = build_schedule(mortgage_with())
    actual = [
        {k: str(v) for k, v in dataclasses.asdict(row).items()} for row in schedule.repayments
    ]
    assert actual == expected
    assert total_interest(schedule) == Decimal("133500.69")
    assert total_repaid(schedule) == Decimal("333500.69")


@pytest.mark.parametrize(
    ("rounding_mode", "expected_repayment"),
    [
        (ROUND_HALF_UP, Decimal("1111.66")),
        (ROUND_HALF_EVEN, Decimal("1111.66")),
        (ROUND_DOWN, Decimal("1111.66")),
        (ROUND_UP, Decimal("1111.67")),
    ],
)
def test_rounding_mode_decides_how_the_repayment_is_rounded(
    rounding_mode: str, expected_repayment: Decimal
) -> None:
    """The level repayment, unrounded 1111.66495…, rounds according to ``rounding_mode``.

    Why: ``rounding_mode`` is a public input that changes every figure. The unrounded value is
    Excel's PMT, from the known-answer workbook, so the expected values don't come from this
    library.
    """
    schedule = build_schedule(mortgage_with(rounding_mode=rounding_mode))
    assert schedule.repayments[0].amount == expected_repayment
    assert schedule.repayments[-1].closing_balance == Decimal("0.00")


def test_principal_is_rounded_to_the_penny() -> None:
    """A principal of £1,000.005 is rounded half up and the schedule starts from £1,000.01.

    Why: The guide promises it. Fractions of a penny can't be lent or repaid.
    """
    schedule = build_schedule(
        mortgage_with(original_principal=Decimal("1000.005"), number_of_repayments=12)
    )
    assert schedule.repayments[0].opening_balance == Decimal("1000.01")
    assert total_repaid(schedule) - total_interest(schedule) == Decimal("1000.01")


def test_zero_rate_loan_repays_principal_in_equal_parts() -> None:
    """At 0%, £1,200 over 12 months is repaid as twelve £100 repayments with no interest.

    Why: The annuity formula divides by zero at a 0% rate, so it takes a separate branch.
    """
    schedule = build_schedule(
        mortgage_with(
            original_principal=Decimal("1200.00"), annual_rate=Decimal("0"), number_of_repayments=12
        )
    )
    assert {row.amount for row in schedule.repayments} == {Decimal("100.00")}
    assert total_interest(schedule) == Decimal("0.00")


@pytest.mark.parametrize(
    ("principal", "annual_rate", "number_of_repayments", "expected_message"),
    [
        (
            Decimal("1.50"),
            Decimal("0"),
            300,
            "A loan of 1.50 at an annual rate of 0 can't be repaid in 300 equal repayments "
            "rounded to the penny: the repayment of 0.01 overpays it at repayment 151, before "
            "the last one. Use fewer repayments or a larger original_principal.",
        ),
        (
            Decimal("1482.59"),
            Decimal("0.24"),
            419,
            "A loan of 1482.59 at an annual rate of 0.24 can't be repaid in 419 equal "
            "repayments rounded to the penny: the repayment of 29.66 overpays it at repayment "
            "417, before the last one. Use fewer repayments or a larger original_principal.",
        ),
    ],
    ids=["1p a month at 0%", "small loan at 24% over 35 years"],
)
def test_loan_that_rounding_would_overpay_is_refused(
    principal: Decimal, annual_rate: Decimal, number_of_repayments: int, expected_message: str
) -> None:
    """A loan whose rounded repayment would clear it before the last repayment is refused.

    Scenarios: £1.50 at 0% over 300 months (1p a month clears it by month 150), and £1,482.59
    at 24% over 419 months, where half-penny rounding compounds over 35 years. The property
    test below found the second kind.

    Why: Rounding the repayment up to the penny overpays slightly each month, and interest
    compounds that. The result must be an explained error, not a negative balance.
    """
    loan = mortgage_with(
        original_principal=principal,
        annual_rate=annual_rate,
        number_of_repayments=number_of_repayments,
    )
    with pytest.raises(InvalidInputError, match=f"^{re.escape(expected_message)}$"):
        build_schedule(loan)


def test_compounded_rounding_can_also_leave_a_large_last_repayment() -> None:
    """At 25% instead of 24%, the same loan builds, but its last repayment is £1,513.48.

    Why: Documents the other side of the overpaying case. When the repayment rounds down,
    compounding leaves a large balance for the last repayment instead of an error.
    """
    schedule = build_schedule(
        mortgage_with(
            original_principal=Decimal("1482.59"),
            annual_rate=Decimal("0.25"),
            number_of_repayments=419,
        )
    )
    assert schedule.repayments[-1].amount == Decimal("1513.48")
    assert schedule.repayments[-1].closing_balance == Decimal("0.00")


def test_building_twice_gives_equal_schedules_linked_to_the_loan() -> None:
    """Two schedules from one loan are equal, and each records that loan.

    Why: Building must be repeatable, and ``schedule.loan`` is how a result is traced back to
    its inputs.
    """
    loan = mortgage_with()
    first, second = build_schedule(loan), build_schedule(loan)
    assert first == second
    assert first.loan is loan


@pytest.mark.parametrize(
    ("make_object", "attribute"),
    [
        (lambda: mortgage_with(), "annual_rate"),
        (lambda: build_schedule(mortgage_with()), "repayments"),
        (lambda: build_schedule(mortgage_with()).repayments[0], "amount"),
    ],
    ids=["loan", "schedule", "row"],
)
def test_loans_schedules_and_rows_are_immutable(make_object: Any, attribute: str) -> None:
    """Assigning to an attribute of a loan, schedule or row raises ``FrozenInstanceError``.

    Why: A schedule must always match the loan it records; nothing can change either later.
    """
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(make_object(), attribute, None)


any_loan = st.builds(
    mortgage_with,
    original_principal=st.decimals(
        min_value=Decimal("1000"), max_value=Decimal("5000000"), places=2
    ),
    annual_rate=st.decimals(min_value=Decimal("0"), max_value=Decimal("0.25"), places=4),
    number_of_repayments=st.integers(min_value=1, max_value=480),
    start_date=st.dates(min_value=date(2000, 1, 1), max_value=date(2100, 12, 31)),
    rounding_mode=st.sampled_from(sorted(ROUNDING_MODES)),
)
"""Any realistic annuity loan: £1,000 to £5m, 0% to 25%, up to 40 years, any start date and
rounding mode."""


@given(loan=any_loan)
def test_any_loan_reconciles_every_row_and_ends_at_zero(loan: Loan) -> None:
    """Any valid loan's rows add up, chain together, and end at 0.00; totals match the principal.

    The only other allowed outcome is the explained overpaying error (see the table above).

    Why: The known answer covers one loan; this covers the rules for every loan, including
    awkward rates, terms, start dates and rounding modes a hand-picked example would miss.
    """
    try:
        schedule = build_schedule(loan)
    except InvalidInputError as error:
        if "overpays it at repayment" not in str(error):
            raise
        return
    previous_closing = loan.original_principal
    for row in schedule.repayments:
        assert row.opening_balance == previous_closing
        assert row.amount == row.interest_paid + row.principal_repaid
        assert row.closing_balance == row.opening_balance - row.principal_repaid
        assert row.closing_balance >= 0
        assert row.accrual_days == (row.due_date - row.accrual_start).days
        previous_closing = row.closing_balance
    assert schedule.repayments[-1].closing_balance == Decimal("0.00")
    assert total_repaid(schedule) - total_interest(schedule) == loan.original_principal
