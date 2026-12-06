"""Tests for money handling in ``loanschedule.internal.money``.

The parametrised tests double as a reference table of how amounts are rounded and checked.
"""

import decimal
from collections.abc import Iterator
from decimal import ROUND_DOWN, Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from loanschedule.internal.money import PENNY, calculation_context, is_whole_pence, round_money

any_amount = st.decimals(
    min_value=Decimal("-1000000000000"),
    max_value=Decimal("1000000000000"),
    allow_nan=False,
    allow_infinity=False,
    places=6,
)
"""Any finite amount up to ±£1 trillion with up to 6 decimal places, for property tests."""


@pytest.fixture
def hostile_global_context() -> Iterator[None]:
    """A caller's global decimal settings chosen to break naive money code.

    Scenario: 3-digit precision, rounding towards zero, and no error traps.
    Expected: library results are identical to those under default settings.
    Source: decision record 07 (calculation context isolation).
    """
    original = decimal.getcontext().copy()
    context = decimal.getcontext()
    context.prec = 3
    context.rounding = ROUND_DOWN
    context.traps[decimal.InvalidOperation] = False
    try:
        yield
    finally:
        decimal.setcontext(original)


@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        ("1.005", "1.01"),  # half a penny rounds up
        ("-1.005", "-1.01"),  # ...and away from zero when negative
        ("1.004999", "1.00"),
        ("2.675", "2.68"),  # the classic float trap: 2.675 is 2.67499... as a float
        ("750", "750.00"),  # whole pounds gain two decimal places
        ("0", "0.00"),
        ("123456789012.345", "123456789012.35"),  # large balances keep every digit
    ],
)
def test_round_money_rounds_half_up_to_the_penny(amount: str, expected: str) -> None:
    """Amounts round to the nearest penny, halves away from zero, always with two decimal places.

    Why: Covers half pennies in both directions, the ``2.675`` float trap, whole pounds and large
    balances; a wrong rule here shifts every repayment by a penny.
    """
    result = round_money(amount=Decimal(amount))
    assert result == Decimal(expected)
    assert result.as_tuple().exponent == -2


@pytest.mark.usefixtures("hostile_global_context")
def test_round_money_ignores_global_decimal_settings() -> None:
    """Rounding gives the same result when the caller's global decimal context is unusual.

    Why: Other code in the user's program can change ``decimal`` settings; schedules mustn't change.
    """
    assert round_money(amount=Decimal("123456.785")) == Decimal("123456.79")


@pytest.mark.usefixtures("hostile_global_context")
def test_calculation_context_traps_invalid_operations() -> None:
    """Inside the calculation context, an invalid operation (0 / 0) raises even if traps are off.

    Why: With traps off, the result would silently be NaN and corrupt every later figure.
    """
    with calculation_context(), pytest.raises(decimal.InvalidOperation):
        Decimal("0") / Decimal("0")


def test_calculation_context_restores_the_callers_settings() -> None:
    """Leaving the calculation context restores the caller's own decimal settings.

    Why: The library mustn't change ``decimal`` behaviour for the rest of the user's program.
    """
    before = decimal.getcontext().prec
    with calculation_context():
        pass
    assert decimal.getcontext().prec == before


@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        ("10.10", True),
        ("10.100", True),  # trailing zeros don't matter
        ("10", True),
        ("-3.50", True),
        ("10.101", False),
        ("0.001", False),
    ],
)
def test_is_whole_pence(amount: str, expected: bool) -> None:
    """Amounts are recognised as whole pence or not, ignoring trailing zeros.

    Why: Used to reject repayments with fractions of a penny from user components.
    """
    assert is_whole_pence(amount=Decimal(amount)) is expected


@given(amount=any_amount)
def test_rounded_money_is_always_whole_pence(amount: Decimal) -> None:
    """Property: for any amount, the rounded result is an exact number of pence."""
    assert is_whole_pence(amount=round_money(amount=amount))


@given(amount=any_amount)
def test_rounding_moves_an_amount_by_at_most_half_a_penny(amount: Decimal) -> None:
    """Property: for any amount, rounding changes it by no more than half a penny.

    Why: A larger change would mean the wrong rounding rule or precision loss.
    """
    assert abs(round_money(amount=amount) - amount) <= PENNY / 2
