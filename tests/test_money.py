"""Tests for money handling in ``loanschedule.internal.money``."""

import decimal
from collections.abc import Iterator
from decimal import ROUND_DOWN, ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal

import pytest

from loanschedule import InvalidInputError
from loanschedule.internal import money
from loanschedule.internal.money import (
    is_whole_pence,
    require_decimal,
    require_rounding_mode,
    round_money,
)


@pytest.fixture
def hostile_global_context() -> Iterator[None]:
    """A caller's global decimal settings chosen to break naive money code.

    Scenario: 3-digit precision, rounding towards zero, and no error traps.
    Expected: library results are identical to those under default settings.
    Source: decision record 0007 (calculation context isolation).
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


# ---------------------------------------------------------------- constants


def test_money_is_pounds_sterling_to_the_penny() -> None:
    """Money is GBP, rounded to 0.01 with ``ROUND_HALF_UP`` by default.

    Why: These constants underpin every figure in a schedule (decision record 0007).
    """
    assert money.CURRENCY == "GBP"
    assert Decimal("0.01") == money.PENNY
    assert money.DEFAULT_ROUNDING == ROUND_HALF_UP


# ---------------------------------------------------------------- round_money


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


def test_round_money_accepts_another_rounding_mode() -> None:
    """A different rounding mode (``ROUND_HALF_EVEN``) is applied when asked for.

    Why: Some lenders round differently; the option must actually take effect.
    """
    assert round_money(amount=Decimal("1.005"), rounding=ROUND_HALF_EVEN) == Decimal("1.00")


@pytest.mark.usefixtures("hostile_global_context")
def test_round_money_ignores_global_decimal_settings() -> None:
    """Rounding gives the same result when the caller's global decimal context is unusual.

    Why: Other code in the user's program can change ``decimal`` settings; schedules mustn't change.
    """
    assert round_money(amount=Decimal("123456.785")) == Decimal("123456.79")


# ---------------------------------------------------------------- is_whole_pence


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


@pytest.mark.usefixtures("hostile_global_context")
def test_is_whole_pence_ignores_global_decimal_settings() -> None:
    """The whole-pence check is unaffected by a 3-digit global precision.

    Why: With low precision a naive check could round 123456.789 and wrongly accept it.
    """
    assert is_whole_pence(amount=Decimal("123456.789")) is False


# ---------------------------------------------------------------- calculation_context


@pytest.mark.usefixtures("hostile_global_context")
def test_calculation_context_uses_full_precision() -> None:
    """Inside the calculation context, division keeps 28 significant digits.

    Why: Interest and annuity formulas lose pennies if intermediate steps are truncated.
    """
    with money.calculation_context():
        assert Decimal("200000") / Decimal("3") == Decimal("66666.66666666666666666666667")


@pytest.mark.usefixtures("hostile_global_context")
def test_calculation_context_traps_invalid_operations() -> None:
    """Inside the calculation context, an invalid operation (0 / 0) raises.

    Why: With traps off, the result would silently be NaN and corrupt every later figure.
    """
    with money.calculation_context(), pytest.raises(decimal.InvalidOperation):
        Decimal("0") / Decimal("0")


def test_calculation_context_restores_the_callers_settings() -> None:
    """Leaving the calculation context restores the caller's own decimal settings.

    Why: The library mustn't change ``decimal`` behaviour for the rest of the user's program.
    """
    before = decimal.getcontext().prec
    with money.calculation_context():
        pass
    assert decimal.getcontext().prec == before


# ---------------------------------------------------------------- require_decimal


def test_require_decimal_returns_a_valid_amount_unchanged() -> None:
    """A finite ``Decimal`` is accepted and returned as the same object."""
    value = Decimal("250000.00")
    assert require_decimal(value=value, name="original_principal") is value


@pytest.mark.parametrize(
    ("value", "type_name", "suggestion"),
    [
        (0.045, "float", 'Decimal("0.045")'),
        (250000, "int", 'Decimal("250000")'),
        ("250000.00", "str", 'Decimal("250000.00")'),
    ],
)
def test_require_decimal_rejects_other_numeric_types_and_shows_the_fix(
    value: object, type_name: str, suggestion: str
) -> None:
    """Floats, ints and strings are refused, naming the argument, the type and the exact fix.

    Why: The message should let users fix the call immediately, e.g. ``Use Decimal("0.045")``.
    """
    with pytest.raises(InvalidInputError) as caught:
        require_decimal(value=value, name="annual_rate")
    message = str(caught.value)
    assert message.startswith("annual_rate must be a Decimal, not ")
    assert type_name in message
    assert suggestion in message


def test_require_decimal_explains_why_floats_are_refused() -> None:
    """The float rejection message explains that floats can't represent amounts exactly.

    Why: Users who don't know about float error would otherwise think the check is pedantic.
    """
    with pytest.raises(InvalidInputError, match="floats can't represent"):
        require_decimal(value=0.1, name="annual_rate")


@pytest.mark.parametrize("value", [True, None, [Decimal("1")]])
def test_require_decimal_rejects_non_numbers(value: object) -> None:
    """Booleans, ``None`` and other objects are refused with a suggested ``Decimal`` amount.

    Why: ``True`` is an int in Python, so it would otherwise slip through as 1.
    """
    with pytest.raises(InvalidInputError, match=r"original_principal must be a Decimal") as caught:
        require_decimal(value=value, name="original_principal")
    assert 'Decimal("100.00")' in str(caught.value)


@pytest.mark.parametrize("value", ["NaN", "sNaN", "Infinity", "-Infinity"])
def test_require_decimal_rejects_nan_and_infinity(value: str) -> None:
    """NaN, signalling NaN and ±Infinity are refused as not finite.

    Why: They are valid ``Decimal``s but meaningless as money, and would poison every calculation.
    """
    with pytest.raises(InvalidInputError, match="original_principal must be a finite number"):
        require_decimal(value=Decimal(value), name="original_principal")


# ---------------------------------------------------------------- require_rounding_mode


@pytest.mark.parametrize("mode", sorted(money.ROUNDING_MODES))
def test_require_rounding_mode_accepts_every_decimal_mode(mode: str) -> None:
    """Every rounding mode defined by the ``decimal`` module is accepted."""
    assert require_rounding_mode(value=mode, name="rounding_mode") == mode


@pytest.mark.parametrize("value", ["HALF_UP", "round_half_up", 0, None])
def test_require_rounding_mode_rejects_anything_else(value: object) -> None:
    """Look-alike strings, numbers and ``None`` are refused as rounding modes.

    Why: A typo such as ``"HALF_UP"`` would otherwise fail later with a less helpful error.
    """
    with pytest.raises(InvalidInputError, match=r"rounding_mode must be one of .*ROUND_HALF_UP"):
        require_rounding_mode(value=value, name="rounding_mode")
