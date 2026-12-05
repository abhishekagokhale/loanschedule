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
    """For any amount, the rounded result is an exact number of pence."""
    assert is_whole_pence(amount=round_money(amount=amount))


@given(amount=amounts)
def test_rounding_moves_an_amount_by_at_most_half_a_penny(amount: Decimal) -> None:
    """For any amount, rounding changes it by no more than half a penny.

    Why: A larger change would mean the wrong rounding rule or precision loss.
    """
    assert abs(round_money(amount=amount) - amount) <= PENNY / 2


@given(amount=amounts)
def test_rounding_twice_changes_nothing(amount: Decimal) -> None:
    """For any amount, rounding an already rounded amount leaves it unchanged.

    Why: Amounts are rounded at several steps; repeated rounding must not drift.
    """
    once = round_money(amount=amount)
    assert round_money(amount=once) == once


@given(amount=amounts)
def test_rounding_is_symmetric_around_zero(amount: Decimal) -> None:
    """For any amount, rounding ``-x`` gives exactly ``-round(x)``.

    Why: Half-up rounding must treat credits and debits of the same size alike.
    """
    assert round_money(amount=-amount) == -round_money(amount=amount)
