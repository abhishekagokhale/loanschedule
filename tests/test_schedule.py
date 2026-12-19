"""Tests for building schedules with ``build_schedule``, summarising them, and their columns.

The whole-schedule comparison with the known answer is in ``tests/test_end_to_end_integration.py``.
Input checks and due dates are tested in ``tests/test_loan.py``.
"""

import dataclasses
import re
from collections.abc import Callable
from datetime import date
from decimal import ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP, ROUND_UP, Decimal
from typing import Any, cast

import pytest
from hypothesis import given
from hypothesis import strategies as st

from loanschedule import (
    InvalidInputError,
    Loan,
    build_schedule,
    to_columns,
    total_interest,
    total_repaid,
)
from loanschedule.internal.money import ROUNDING_MODES

MakeMortgage = Callable[..., Loan]
"""The type of the ``mortgage_with`` fixture from ``conftest.py``."""


def exactly(message: str) -> str:
    """Return a ``pytest.raises`` pattern that matches ``message`` exactly and nothing else."""
    return f"^{re.escape(message)}$"


NOT_A_LOAN = (
    "loan must be a Loan, but received {received}. Use, for example, Loan(original_principal=..., "
    "annual_rate=..., number_of_repayments=..., start_date=...)."
)


@pytest.mark.parametrize(
    ("value", "received"),
    [
        (None, "None (NoneType)"),
        ("LOAN-001", "'LOAN-001' (str)"),
        (200_000, "200000 (int)"),
        (200_000.0, "200000.0 (float)"),
    ],
)
def test_build_schedule_refuses_anything_but_a_loan(value: object, received: str) -> None:
    """Passing ``None``, text or a number instead of a ``Loan`` raises ``InvalidInputError``.

    Why: Without the check, the mistake would surface as a confusing ``AttributeError`` from
    inside the library. The message says what was received and how to make a ``Loan``.
    """
    with pytest.raises(InvalidInputError, match=exactly(NOT_A_LOAN.format(received=received))):
        build_schedule(cast(Any, value))


@pytest.mark.parametrize(
    ("rounding_mode", "expected_repayment"),
    [
        (ROUND_HALF_UP, Decimal("1_111.66")),
        (ROUND_HALF_EVEN, Decimal("1_111.66")),
        (ROUND_DOWN, Decimal("1_111.66")),
        (ROUND_UP, Decimal("1_111.67")),
    ],
)
def test_rounding_mode_decides_how_the_repayment_is_rounded(
    mortgage_with: MakeMortgage, rounding_mode: str, expected_repayment: Decimal
) -> None:
    """The equal repayment, unrounded 1111.66495…, rounds according to ``rounding_mode``.

    Why: ``rounding_mode`` is a public input that changes every figure. The unrounded value is
    Excel's PMT, from the known-answer workbook, so the expected values don't come from this
    library.
    """
    schedule = build_schedule(mortgage_with(rounding_mode=rounding_mode))
    assert schedule.repayments[0].amount == expected_repayment
    assert schedule.repayments[-1].closing_balance == Decimal("0.00")


def test_principal_is_rounded_to_the_penny(mortgage_with: MakeMortgage) -> None:
    """A principal of £1,000.005 is rounded half up and the schedule starts from £1,000.01.

    Why: The guide promises it. Fractions of a penny can't be lent or repaid.
    """
    schedule = build_schedule(
        mortgage_with(original_principal=Decimal("1_000.005"), number_of_repayments=12)
    )
    assert schedule.repayments[0].opening_balance == Decimal("1_000.01")
    assert total_repaid(schedule) - total_interest(schedule) == Decimal("1_000.01")


def test_zero_rate_loan_repays_principal_in_equal_parts(mortgage_with: MakeMortgage) -> None:
    """At 0%, £1,200 over 12 months is repaid as twelve £100 repayments with no interest.

    Why: Interest-free loans are real, e.g. buy now, pay later plans that charge no interest
    when repaid on schedule. The annuity formula divides by zero at a 0% rate, so these take a
    separate branch.
    """
    schedule = build_schedule(
        mortgage_with(
            original_principal=Decimal("1_200.00"),
            annual_rate=Decimal("0"),
            number_of_repayments=12,
        )
    )
    assert {repayment.amount for repayment in schedule.repayments} == {Decimal("100.00")}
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
            Decimal("1_482.59"),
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
    mortgage_with: MakeMortgage,
    principal: Decimal,
    annual_rate: Decimal,
    number_of_repayments: int,
    expected_message: str,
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
    with pytest.raises(InvalidInputError, match=exactly(expected_message)):
        build_schedule(loan)


def test_compounded_rounding_can_also_leave_a_large_last_repayment(
    mortgage_with: MakeMortgage,
) -> None:
    """At 25% instead of 24%, the same loan builds, but its last repayment is £1,513.48.

    Why: Documents the other side of the overpaying case. When the repayment rounds down,
    compounding leaves a large balance for the last repayment instead of an error.
    """
    schedule = build_schedule(
        mortgage_with(
            original_principal=Decimal("1_482.59"),
            annual_rate=Decimal("0.25"),
            number_of_repayments=419,
        )
    )
    assert schedule.repayments[-1].amount == Decimal("1_513.48")
    assert schedule.repayments[-1].closing_balance == Decimal("0.00")


def test_building_twice_gives_equal_schedules_linked_to_the_loan(
    mortgage_with: MakeMortgage,
) -> None:
    """Two schedules from one loan are equal, and each records that loan.

    Why: Building must be repeatable, and ``schedule.loan`` is how a result is traced back to
    its inputs.
    """
    loan = mortgage_with()
    first, second = build_schedule(loan), build_schedule(loan)
    assert first == second
    assert first.loan is loan


@pytest.mark.parametrize(
    ("record", "attribute"),
    [("loan", "annual_rate"), ("schedule", "repayments"), ("repayment", "amount")],
)
def test_loans_schedules_and_repayments_are_immutable(
    mortgage_with: MakeMortgage, record: str, attribute: str
) -> None:
    """Assigning to an attribute of a loan, schedule or repayment raises ``FrozenInstanceError``.

    Why: A schedule must always match the loan it records; nothing can change either later.
    """
    loan = mortgage_with()
    schedule = build_schedule(loan)
    records = {"loan": loan, "schedule": schedule, "repayment": schedule.repayments[0]}
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(records[record], attribute, None)


COLUMN_SCHEMA = [
    "loan_id",
    "scenario_label",
    "repayment_number",
    "accrual_start",
    "due_date",
    "accrual_days",
    "opening_balance",
    "annual_rate",
    "amount",
    "interest_paid",
    "interest_capitalised",
    "principal_repaid",
    "closing_balance",
    "original_principal",
    "currency",
]
"""The documented column order of ``to_columns``."""

MONEY_COLUMNS = [
    "opening_balance",
    "amount",
    "interest_paid",
    "interest_capitalised",
    "principal_repaid",
    "closing_balance",
    "original_principal",
]


def test_to_columns_follows_the_documented_schema(mortgage_with: MakeMortgage) -> None:
    """The columns are exactly the documented 15, in order, each one value per repayment.

    Why: The column names and order are a contract: users' DataFrame code and the planned
    exports rely on them, so any change must be deliberate.
    """
    schedule = build_schedule(mortgage_with(loan_id="LOAN-001"))
    columns = to_columns(schedule)
    assert list(columns) == COLUMN_SCHEMA
    assert {len(values) for values in columns.values()} == {300}


def test_to_columns_gives_each_column_one_type_and_one_scale(mortgage_with: MakeMortgage) -> None:
    """Each column holds one Python type; money has 2 decimal places and the rate exactly 10.

    Why: DataFrame libraries read a column as one type with one fixed scale, so a stray 1 or
    3 decimal places, or a mixed type, would change the column's type or lose precision.
    """
    columns = to_columns(build_schedule(mortgage_with(loan_id="LOAN-001")))
    assert {name: {type(value) for value in values} for name, values in columns.items()} == {
        "loan_id": {str},
        "scenario_label": {str},
        "repayment_number": {int},
        "accrual_start": {date},
        "due_date": {date},
        "accrual_days": {int},
        "annual_rate": {Decimal},
        **{name: {Decimal} for name in MONEY_COLUMNS},
        "currency": {str},
    }
    for name in MONEY_COLUMNS:
        assert {cast(Decimal, value).as_tuple().exponent for value in columns[name]} == {-2}
    assert {cast(Decimal, value).as_tuple().exponent for value in columns["annual_rate"]} == {-10}


def test_to_columns_matches_the_repayments_and_repeats_the_loan(
    mortgage_with: MakeMortgage,
) -> None:
    """Each repayment column equals that field of every repayment; loan columns repeat the loan.

    Why: The columns must be the same figures as the schedule, rearranged, and every row must
    say which loan it belongs to once several schedules share a table.
    """
    loan = mortgage_with(loan_id="LOAN-001", scenario_label="rates +2%")
    schedule = build_schedule(loan)
    columns = to_columns(schedule)
    for name in COLUMN_SCHEMA[2:13]:
        assert columns[name] == [getattr(repayment, name) for repayment in schedule.repayments]
    assert set(columns["loan_id"]) == {"LOAN-001"}
    assert set(columns["scenario_label"]) == {"rates +2%"}
    assert set(columns["original_principal"]) == {Decimal("200_000.00")}
    assert set(columns["currency"]) == {"GBP"}


any_loan_inputs = st.fixed_dictionaries(
    {
        "original_principal": st.decimals(
            min_value=Decimal("1_000"), max_value=Decimal("5_000_000"), places=2
        ),
        "annual_rate": st.decimals(min_value=Decimal("0"), max_value=Decimal("0.25"), places=4),
        "number_of_repayments": st.integers(min_value=1, max_value=480),
        "start_date": st.dates(min_value=date(2000, 1, 1), max_value=date(2100, 12, 31)),
        "rounding_mode": st.sampled_from(sorted(ROUNDING_MODES)),
    }
)
"""Any realistic annuity loan: £1,000 to £5m, 0% to 25%, up to 40 years, any start date and
rounding mode."""


@given(inputs=any_loan_inputs)
def test_any_loan_reconciles_every_repayment_and_ends_at_zero(
    mortgage_with: MakeMortgage, inputs: dict[str, Any]
) -> None:
    """Any valid loan's repayments add up, chain together, and end at 0.00.

    The totals must also match the principal, and its columns must line up with 2 decimal places
    for money. The only other allowed outcome is the explained
    overpaying error (see the table above).

    Why: The known answer covers one loan; this covers the rules for every loan, including
    awkward rates, terms, start dates and rounding modes a hand-picked example would miss.
    """
    loan = mortgage_with(**inputs)
    try:
        schedule = build_schedule(loan)
    except InvalidInputError as error:
        if "overpays it at repayment" not in str(error):
            raise
        return
    previous_closing = loan.original_principal
    for repayment in schedule.repayments:
        assert repayment.opening_balance == previous_closing
        assert repayment.amount == repayment.interest_paid + repayment.principal_repaid
        assert repayment.closing_balance == repayment.opening_balance - repayment.principal_repaid
        assert repayment.closing_balance >= 0
        assert repayment.accrual_days == (repayment.due_date - repayment.accrual_start).days
        previous_closing = repayment.closing_balance
    assert schedule.repayments[-1].closing_balance == Decimal("0.00")
    assert total_repaid(schedule) - total_interest(schedule) == loan.original_principal
    columns = to_columns(schedule)
    assert {len(values) for values in columns.values()} == {len(schedule.repayments)}
    assert {cast(Decimal, value).as_tuple().exponent for value in columns["amount"]} == {-2}
