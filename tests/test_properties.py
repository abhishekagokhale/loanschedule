"""Property-based tests: rules that must hold for any input, checked with Hypothesis.

Later slices add properties for schedules (every row reconciles, the final balance is zero).
"""

from decimal import Decimal

from hypothesis import given
from hypothesis import strategies as st

from loanschedule.internal.money import PENNY, is_whole_pence, round_money

amounts = st.decimals(
    min_value=Decimal("-1000000000000"),
    max_value=Decimal("1000000000000"),
    allow_nan=False,
    allow_infinity=False,
    places=6,
)


@given(amount=amounts)
def test_rounded_money_is_always_whole_pence(amount: Decimal) -> None:
    assert is_whole_pence(amount=round_money(amount=amount))


@given(amount=amounts)
def test_rounding_moves_an_amount_by_at_most_half_a_penny(amount: Decimal) -> None:
    assert abs(round_money(amount=amount) - amount) <= PENNY / 2


@given(amount=amounts)
def test_rounding_twice_changes_nothing(amount: Decimal) -> None:
    once = round_money(amount=amount)
    assert round_money(amount=once) == once


@given(amount=amounts)
def test_rounding_is_symmetric_around_zero(amount: Decimal) -> None:
    """Half-up rounding treats a debit and a credit of the same size alike."""
    assert round_money(amount=-amount) == -round_money(amount=amount)
