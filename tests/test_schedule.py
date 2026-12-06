"""Tests for building schedules with ``ScheduleBuilder``.

The known-answer test compares a whole schedule with figures calculated independently in a
spreadsheet. The parametrised tables double as a reference for input checks and due dates.
"""

import csv
import dataclasses
import re
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, cast

import pytest
from hypothesis import given
from hypothesis import strategies as st

from loanschedule import (
    InvalidInputError,
    RepaymentFrequency,
    ScheduleBuilder,
)

KNOWN_ANSWERS = Path(__file__).parent / "data" / "known_answers"

MORTGAGE: dict[str, Any] = {
    "original_principal": Decimal("200000.00"),
    "annual_rate": Decimal("0.045"),
    "number_of_repayments": 300,
    "start_date": date(2027, 1, 1),
}
"""A 25-year £200,000 repayment mortgage at 4.5%, the known-answer loan."""


def mortgage_with(**changes: Any) -> ScheduleBuilder:
    """Return a builder for :data:`MORTGAGE` with some inputs changed."""
    return ScheduleBuilder(**(MORTGAGE | changes))


def test_schedule_matches_the_known_answer_to_the_penny() -> None:
    """Every field of all 300 rows matches the spreadsheet-calculated known answer.

    Scenario: £200,000 at 4.5% over 300 monthly repayments from 1 January 2027.
    Source: ``tests/data/known_answers/annuity_200k_4.5pct_300m.csv``, exported from the
    workbook beside it, which uses Excel's PMT, EDATE and ROUND.

    Why: This is the library's core promise. Totals can match while individual rows are wrong,
    so every row is compared.
    """
    with (KNOWN_ANSWERS / "annuity_200k_4.5pct_300m.csv").open(encoding="utf-8") as file:
        expected = list(csv.DictReader(line for line in file if not line.startswith("#")))
    schedule = ScheduleBuilder(**MORTGAGE).build_schedule()
    actual = [{k: str(v) for k, v in dataclasses.asdict(row).items()} for row in schedule]
    assert actual == expected
    assert schedule.total_interest == Decimal("133500.69")
    assert schedule.total_repaid == Decimal("333500.69")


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
def test_invalid_input_is_refused_when_the_builder_is_created(
    changes: dict[str, Any], expected_message: str
) -> None:
    """Each invalid input raises ``InvalidInputError`` naming the argument, value and fix.

    Why: Errors surface where the mistake was made, before any calculation, so an invalid
    builder can never exist. The same checks apply to ``replace()``.
    """
    with pytest.raises(InvalidInputError, match=f"^{re.escape(expected_message)}$"):
        mortgage_with(**changes)
    with pytest.raises(InvalidInputError, match=f"^{re.escape(expected_message)}$"):
        ScheduleBuilder(**MORTGAGE).replace(**changes)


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
    """Inputs at the edge of what's allowed build a schedule.

    Why: Shows where each limit sits: a 0% rate, trailing zeros beyond 10 decimal places,
    exactly 10 decimal places, and a single repayment are all valid.
    """
    assert len(mortgage_with(**changes).build_schedule()) > 0


def test_arguments_must_be_named() -> None:
    """Passing the builder's inputs by position raises ``TypeError``.

    Why: Principal, rate and number of repayments are easy to swap by mistake.
    """
    with pytest.raises(TypeError, match="positional"):
        cast(Any, ScheduleBuilder)(Decimal("200000.00"), Decimal("0.045"), 300, date(2027, 1, 1))


def test_builder_shows_every_input_including_defaults() -> None:
    """The builder's ``repr`` lists every input, including the defaults not passed.

    Why: Users inspect a builder before building, e.g. to confirm the rounding mode.
    """
    assert repr(ScheduleBuilder(**MORTGAGE)) == (
        "ScheduleBuilder(original_principal=Decimal('200000.00'), "
        "annual_rate=Decimal('0.045'), number_of_repayments=300, "
        "start_date=datetime.date(2027, 1, 1), "
        "repayment_frequency=<RepaymentFrequency.MONTHLY: 12>, loan_id=None, "
        "scenario_label='contractual', rounding_mode='ROUND_HALF_UP')"
    )
    assert ScheduleBuilder(**MORTGAGE).rounding_mode == ROUND_HALF_UP


def test_building_twice_gives_equal_schedules_linked_to_the_builder() -> None:
    """Two schedules from one builder are equal, and each points back to that builder.

    Why: Building must be repeatable, and ``schedule.builder`` is how a result is traced back
    to its inputs.
    """
    builder = ScheduleBuilder(**MORTGAGE)
    first, second = builder.build_schedule(), builder.build_schedule()
    assert first == second
    assert first.builder is builder


def test_replace_changes_only_the_named_inputs() -> None:
    """``replace()`` returns a new builder with the named inputs changed and the rest kept.

    Why: What-if scenarios must differ from the base loan only where intended.
    """
    base = ScheduleBuilder(**MORTGAGE)
    what_if = base.replace(annual_rate=Decimal("0.065"), scenario_label="rates +2%")
    assert what_if == mortgage_with(annual_rate=Decimal("0.065"), scenario_label="rates +2%")
    assert base.annual_rate == Decimal("0.045")
    assert what_if.build_schedule().scenario_label == "rates +2%"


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
    rather than drifting to the 28th for the rest of the loan.
    """
    builder = mortgage_with(start_date=start_date, number_of_repayments=3)
    assert list(builder.due_dates) == expected_due_dates
    assert [row.due_date for row in builder.build_schedule()] == expected_due_dates


def test_derived_properties_describe_the_loan() -> None:
    """A 300-repayment monthly loan has 12 repayments a year, a 25-year term and a known end.

    Why: Users check these before building, and ``maturity_date`` must agree with the schedule.
    """
    builder = ScheduleBuilder(**MORTGAGE)
    assert builder.repayments_per_year == 12
    assert builder.term_years == Decimal("25")
    assert builder.maturity_date == date(2052, 1, 1)
    assert builder.maturity_date == builder.build_schedule()[-1].due_date
    assert builder.repayment_frequency is RepaymentFrequency.MONTHLY


def test_zero_rate_loan_repays_principal_in_equal_parts() -> None:
    """At 0%, £1,200 over 12 months is repaid as twelve £100 repayments with no interest.

    Why: The annuity formula divides by zero at a 0% rate, so it takes a separate branch.
    """
    schedule = mortgage_with(
        original_principal=Decimal("1200.00"), annual_rate=Decimal("0"), number_of_repayments=12
    ).build_schedule()
    assert {row.amount for row in schedule} == {Decimal("100.00")}
    assert schedule.total_interest == Decimal("0.00")


def test_loan_that_rounding_would_overpay_is_refused() -> None:
    """£1.50 over 300 repayments at 0% is refused, because 1p a month repays it by month 150.

    Why: Rounding a repayment up to the penny would push the balance below zero before the last
    repayment. That must be an explained error, not a negative balance.
    """
    message = (
        "original_principal Decimal('1.50') can't be repaid in 300 equal repayments rounded to "
        "the penny: the repayment of 0.01 overpays the loan at repayment 151, before the last "
        "one. Use fewer repayments or a larger original_principal."
    )
    tiny = mortgage_with(original_principal=Decimal("1.50"), annual_rate=Decimal("0"))
    with pytest.raises(InvalidInputError, match=f"^{re.escape(message)}$"):
        tiny.build_schedule()


def test_schedule_behaves_as_a_sequence_of_rows() -> None:
    """A schedule supports ``len``, indexing from either end, iteration and ``repayments``.

    Why: Rows are created from columns on demand, so each way of reaching them must agree.
    """
    schedule = ScheduleBuilder(**MORTGAGE).build_schedule()
    rows = list(schedule)
    assert len(schedule) == len(rows) == 300
    assert schedule[0] == rows[0]
    assert schedule[-1] == rows[299]
    assert schedule.repayments == tuple(rows)
    with pytest.raises(IndexError):
        schedule[300]


@pytest.mark.parametrize(
    ("make_object", "attribute"),
    [
        (lambda: ScheduleBuilder(**MORTGAGE), "annual_rate"),
        (lambda: ScheduleBuilder(**MORTGAGE).build_schedule(), "builder"),
        (lambda: ScheduleBuilder(**MORTGAGE).build_schedule()[0], "amount"),
    ],
    ids=["builder", "schedule", "row"],
)
def test_builders_schedules_and_rows_are_immutable(make_object: Any, attribute: str) -> None:
    """Assigning to an attribute of a builder, schedule or row raises ``FrozenInstanceError``.

    Why: A schedule must always match the builder it records; nothing can change either later.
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
)
"""Any realistic annuity loan: £1,000 to £5m, 0% to 25%, up to 40 years of monthly repayments."""


@given(builder=any_loan)
def test_any_loan_reconciles_every_row_and_ends_at_zero(builder: ScheduleBuilder) -> None:
    """Any valid loan's rows add up, chain together, and end at 0.00; totals match the principal.

    The only other allowed outcome is the explained overpaying error, which Hypothesis finds for
    small loans at high rates over long terms (e.g. £1,482.59 over 419 months).

    Why: The known answer covers one loan; this covers the rules for every loan, including
    awkward rates and terms a hand-picked example would miss.
    """
    try:
        schedule = builder.build_schedule()
    except InvalidInputError as error:
        if "overpays the loan at repayment" not in str(error):
            raise
        return
    previous_closing = builder.original_principal
    for row in schedule:
        assert row.opening_balance == previous_closing
        assert row.amount == row.interest_paid + row.principal_repaid
        assert row.closing_balance == row.opening_balance - row.principal_repaid
        assert row.closing_balance >= 0
        previous_closing = row.closing_balance
    assert schedule[-1].closing_balance == Decimal("0.00")
    assert schedule.total_repaid - schedule.total_interest == builder.original_principal
