"""Tests for the internal calculation in ``loanschedule.internal.calculation``.

Covers the calculation steps, and how the schedule responds when the rate changes from one
repayment to the next. The known answers, including one where the rate changes, are in
``tests/test_end_to_end_integration.py``; the public ``build_schedule`` is tested in
``tests/test_schedule.py``.
"""

import re
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

from loanschedule import CalculationError, InvalidInputError
from loanschedule.internal import calculation
from loanschedule.internal.calculation import (
    calculate_annuity_schedule,
    check_final_balance,
    check_repayment_adds_up,
    equal_repayment,
)
from loanschedule.internal.dates import repayment_dates
from loanschedule.internal.money import ZERO_AMOUNT, calculation_context

FIXED, REVERSION = Decimal("0.045"), Decimal("0.0699")
"""The known-answer loan's rates: 4.5% for the first 24 repayments, then 6.99%."""


def monthly_schedule(
    annual_rates: tuple[Decimal, ...], original_principal: Decimal = Decimal("200_000.00")
) -> tuple[dict[str, Any], ...]:
    """Return the rows of a monthly annuity from 1 January 2027, one per rate given."""
    start = date(2027, 1, 1)
    return calculate_annuity_schedule(
        original_principal=original_principal,
        annual_rates=annual_rates,
        start_date=start,
        due_dates=repayment_dates(
            start_date=start, number_of_repayments=len(annual_rates), repayments_per_year=12
        ),
        repayments_per_year=12,
        row_factory=dict,
    )


def count_recalculations(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """Spy on ``equal_repayment``: return a list that records each call's repayments left."""
    repayments_left: list[int] = []
    original = calculation.equal_repayment

    def spy(**arguments: Any) -> Decimal:
        repayments_left.append(arguments["number_of_repayments"])
        return original(**arguments)

    monkeypatch.setattr(calculation, "equal_repayment", spy)
    return repayments_left


@pytest.mark.parametrize(
    ("principal", "annual_rate", "number_of_repayments", "expected"),
    [
        (Decimal("200_000.00"), Decimal("0.045"), 300, Decimal("1_111.66")),
        (Decimal("150_000.00"), Decimal("0.0399"), 360, Decimal("715.26")),
        (Decimal("25_000.00"), Decimal("0.069"), 60, Decimal("493.85")),
        (Decimal("10_000.00"), Decimal("0.12"), 12, Decimal("888.49")),
        (Decimal("500_000.00"), Decimal("0.0525"), 240, Decimal("3_369.22")),
        (Decimal("1_000.00"), Decimal("0.15"), 3, Decimal("341.70")),
    ],
)
def test_equal_repayment_matches_excel_pmt(
    principal: Decimal, annual_rate: Decimal, number_of_repayments: int, expected: Decimal
) -> None:
    """The equal repayment equals ``ROUND(PMT(rate/12, n, -principal), 2)`` for monthly loans.

    Why: Users check schedules against Excel. Expected values were calculated with ``PMT`` in a
    spreadsheet, not with this library.
    """
    repayment = equal_repayment(
        principal=principal,
        periodic_rate=annual_rate / 12,
        number_of_repayments=number_of_repayments,
    )
    assert repayment == expected


@pytest.mark.parametrize(
    ("figures", "expected_message"),
    [
        (
            {"amount": Decimal("1_111.67")},
            "Repayment 1 doesn't add up: expected a repayment of 1111.66 (interest plus "
            "principal), but calculated 1111.67.",
        ),
        (
            {"closing_balance": Decimal("199_638.33")},
            "Repayment 1 doesn't balance: expected a closing balance of 199638.34, "
            "but calculated 199638.33.",
        ),
    ],
)
def test_row_that_does_not_add_up_raises_calculation_error(
    figures: dict[str, Decimal], expected_message: str
) -> None:
    """A row whose repayment or closing balance is a penny out raises ``CalculationError``.

    Why: These checks are the safety net that stops a library bug producing a wrong schedule
    silently. They can't fail through the public interface, so they are tested directly.
    """
    row = {
        "opening_balance": Decimal("200_000.00"),
        "amount": Decimal("1_111.66"),
        "interest_paid": Decimal("750.00"),
        "interest_capitalised": ZERO_AMOUNT,
        "principal_repaid": Decimal("361.66"),
        "closing_balance": Decimal("199_638.34"),
    } | figures
    with pytest.raises(CalculationError, match=f"^{re.escape(expected_message)}$"):
        check_repayment_adds_up(repayment_number=1, **row)


def test_wrong_final_balance_raises_calculation_error() -> None:
    """A schedule ending a penny away from the expected final balance raises ``CalculationError``.

    Why: Guarantees a fully repaid loan really ends at 0.00, whatever happened in between.
    """
    message = (
        "The schedule doesn't end at the expected balance: expected 0.00, "
        "but the last closing balance is 0.01."
    )
    with pytest.raises(CalculationError, match=f"^{re.escape(message)}$"):
        check_final_balance(final_balance=Decimal("0.01"), expected_final_balance=ZERO_AMOUNT)


def test_repayment_is_recalculated_only_when_the_rate_changes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A 2-year fix reverting to 6.99% solves the repayment twice: at the start and the switch.

    The first solve covers all 300 repayments at 4.5%; the second the 276 left at 6.99%, from
    the balance then. Repayments are level within each rate: £1,111.66, then £1,392.48.

    Why: Recalculating every repayment would re-round the repayment each month, so it would
    drift by pennies instead of staying level while the rate holds (decision record 11).
    """
    repayments_left = count_recalculations(monkeypatch)
    rows = monthly_schedule((FIXED,) * 24 + (REVERSION,) * 276)
    assert repayments_left == [300, 276]
    assert {row["amount"] for row in rows[:24]} == {Decimal("1_111.66")}
    assert {row["amount"] for row in rows[24:-1]} == {Decimal("1_392.48")}
    assert rows[24]["opening_balance"] == Decimal("190_935.36")
    assert rows[-1]["closing_balance"] == ZERO_AMOUNT


def test_a_single_rate_is_solved_once_as_before(monkeypatch: pytest.MonkeyPatch) -> None:
    """The same rate for every repayment solves the equal repayment once, over all of them.

    Why: Fixed-rate loans must give exactly the figures they did before rates could change.
    """
    repayments_left = count_recalculations(monkeypatch)
    rows = monthly_schedule((FIXED,) * 300)
    assert repayments_left == [300]
    assert {row["amount"] for row in rows[:-1]} == {Decimal("1_111.66")}


def test_a_rate_written_differently_is_not_a_change(monkeypatch: pytest.MonkeyPatch) -> None:
    """``0.045`` then ``0.0450000`` is the same rate, so there's no recalculation at the switch.

    Why: Rates are compared by value. A rate written with more decimal places must not reset
    the repayment, or the schedule would change for no reason.
    """
    repayments_left = count_recalculations(monkeypatch)
    monthly_schedule((Decimal("0.045"),) * 12 + (Decimal("0.0450000"),) * 12)
    assert repayments_left == [24]


def test_each_row_shows_its_own_rate_to_10_decimal_places() -> None:
    """Each row's ``annual_rate`` is the rate used for that repayment, with 10 decimal places.

    Why: The rate column is how users see where the rate changed, and it has one fixed scale
    for DataFrames.
    """
    rows = monthly_schedule((FIXED, FIXED, REVERSION))
    assert [row["annual_rate"] for row in rows] == [
        Decimal("0.0450000000"),
        Decimal("0.0450000000"),
        Decimal("0.0699000000"),
    ]


def test_a_rate_change_at_the_last_repayment_still_closes_the_loan(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A change at the final repayment recalculates over one repayment and ends at 0.00.

    Why: The last repayment is the opening balance plus interest anyway, so the recalculation
    there must not leave a balance or a penny out.
    """
    repayments_left = count_recalculations(monkeypatch)
    rows = monthly_schedule((FIXED,) * 11 + (REVERSION,))
    assert repayments_left == [12, 1]
    last = rows[-1]
    assert last["amount"] == last["opening_balance"] + last["interest_paid"]
    assert last["closing_balance"] == ZERO_AMOUNT


def test_a_rate_change_that_rounding_would_overpay_names_where_the_repayment_was_set() -> None:
    """A repayment recalculated at a rate change, then overpaying through rounding, is refused.

    Scenario: £1.50 at 4.5% for one repayment, then 0% over the 299 left: the 1p repayment
    set at repayment 2 clears the loan by repayment 151.

    Why: With changing rates the repayment may not have been set at the start, so the error
    must say which repayment and rate set it.
    """
    message = (
        "A loan of 1.50 can't be repaid in 300 equal repayments rounded to the penny: the "
        "repayment of 0.01, set at repayment 2 for an annual rate of 0, overpays it at "
        "repayment 152, before the last one. Use fewer repayments or a larger "
        "original_principal."
    )
    with pytest.raises(InvalidInputError, match=f"^{re.escape(message)}$"):
        monthly_schedule((FIXED,) + (Decimal("0"),) * 299, original_principal=Decimal("1.50"))


def test_one_rate_per_repayment_is_required() -> None:
    """Fewer rates than due dates raises ``CalculationError``, naming both counts.

    Why: The caller builds the rates; a mismatch is a library bug, and must not silently drop
    repayments.
    """
    message = (
        "Expected one annual rate per repayment (3), but received 2. This is a bug in "
        "loanschedule: please report it."
    )
    with pytest.raises(CalculationError, match=f"^{re.escape(message)}$"):
        calculate_annuity_schedule(
            original_principal=Decimal("1_000.00"),
            annual_rates=(FIXED, FIXED),
            start_date=date(2027, 1, 1),
            due_dates=(date(2027, 2, 1), date(2027, 3, 1), date(2027, 4, 1)),
            repayments_per_year=12,
            row_factory=dict,
        )


any_step_rates = st.lists(
    st.tuples(
        st.integers(min_value=1, max_value=120),
        st.decimals(min_value=Decimal("0"), max_value=Decimal("0.25"), places=4),
    ),
    min_size=1,
    max_size=6,
)
"""Up to 6 rate periods, each 1 to 120 repayments long at 0% to 25%."""


@given(
    steps=any_step_rates,
    principal=st.decimals(min_value=Decimal("1_000"), max_value=Decimal("5_000_000"), places=2),
)
def test_any_step_rate_loan_reconciles_every_repayment_and_ends_at_zero(
    steps: list[tuple[int, Decimal]], principal: Decimal
) -> None:
    """Any loan whose rate steps up and down reconciles, ends at 0.00 and recalculates correctly.

    Every repayment adds up and the balances chain together. The repayment is solved once at
    the start and once at each rate change, and nowhere else. Each time, it is the equal
    repayment for that repayment's opening balance, its rate and the repayments left, and it
    holds until the next change (the last repayment clears the balance instead). The only
    other allowed outcome is the explained overpaying error.

    Why: A recalculation from the original principal, or over the original number of
    repayments, still gives a schedule that adds up and ends at 0.00, because the last
    repayment absorbs the difference. Checking each solved repayment's amount catches those,
    for combinations of rate changes a hand-picked example would miss.
    """
    annual_rates = tuple(rate for length, rate in steps for _ in range(length))
    with pytest.MonkeyPatch.context() as monkeypatch:
        repayments_left = count_recalculations(monkeypatch)
        try:
            rows = monthly_schedule(annual_rates, original_principal=principal)
        except InvalidInputError as error:
            if "overpays it at repayment" not in str(error):
                raise
            return
    changes = [
        index
        for index, rate in enumerate(annual_rates)
        if index == 0 or rate != annual_rates[index - 1]
    ]
    assert repayments_left == [len(annual_rates) - index for index in changes]
    previous_closing = principal
    for index, row in enumerate(rows):
        assert row["opening_balance"] == previous_closing
        assert row["amount"] == row["interest_paid"] + row["principal_repaid"]
        assert row["closing_balance"] == row["opening_balance"] - row["principal_repaid"]
        assert row["closing_balance"] >= 0
        if index < len(rows) - 1:
            if index in changes:
                with calculation_context():
                    periodic_rate = annual_rates[index] / 12
                assert row["amount"] == equal_repayment(
                    principal=row["opening_balance"],
                    periodic_rate=periodic_rate,
                    number_of_repayments=len(rows) - index,
                )
            else:
                assert row["amount"] == rows[index - 1]["amount"]
        previous_closing = row["closing_balance"]
    assert rows[-1]["closing_balance"] == ZERO_AMOUNT
