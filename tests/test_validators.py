"""Tests for the input validators in ``loanschedule.internal.validators``."""

from decimal import Decimal

import pytest

from loanschedule import InvalidInputError
from loanschedule.internal import money
from loanschedule.internal.validators import validate_decimal, validate_rounding_mode

# ---------------------------------------------------------------- validate_decimal


def test_validate_decimal_accepts_a_valid_amount() -> None:
    """A finite ``Decimal`` passes: no exception is raised.

    Why: Valid inputs must never be rejected; the validator only raises for bad values.
    """
    validate_decimal(value=Decimal("250000.00"), name="original_principal")


@pytest.mark.parametrize(
    ("value", "type_name", "suggestion"),
    [
        (0.045, "float", 'Decimal("0.045")'),
        (250000, "int", 'Decimal("250000")'),
        ("250000.00", "str", 'Decimal("250000.00")'),
    ],
)
def test_validate_decimal_rejects_other_numeric_types_and_shows_the_fix(
    value: object, type_name: str, suggestion: str
) -> None:
    """Floats, ints and strings are refused, naming the argument, the type and the exact fix.

    Why: The message should let users fix the call immediately, e.g. ``Use Decimal("0.045")``.
    """
    with pytest.raises(InvalidInputError) as caught:
        validate_decimal(value=value, name="annual_rate")
    message = str(caught.value)
    assert message.startswith("annual_rate must be a Decimal, not ")
    assert type_name in message
    assert suggestion in message


def test_validate_decimal_explains_why_floats_are_refused() -> None:
    """The float rejection message explains that floats can't represent amounts exactly.

    Why: Users who don't know about float error would otherwise think the check is pedantic.
    """
    with pytest.raises(InvalidInputError, match="floats can't represent"):
        validate_decimal(value=0.1, name="annual_rate")


@pytest.mark.parametrize("value", [True, None, [Decimal("1")]])
def test_validate_decimal_rejects_non_numbers(value: object) -> None:
    """Booleans, ``None`` and other objects are refused with a suggested ``Decimal`` amount.

    Why: ``True`` is an int in Python, so it would otherwise slip through as 1.
    """
    with pytest.raises(InvalidInputError, match=r"original_principal must be a Decimal") as caught:
        validate_decimal(value=value, name="original_principal")
    assert 'Decimal("100.00")' in str(caught.value)


@pytest.mark.parametrize("value", ["NaN", "sNaN", "Infinity", "-Infinity"])
def test_validate_decimal_rejects_nan_and_infinity(value: str) -> None:
    """NaN, signalling NaN and ±Infinity are refused as not finite.

    Why: They are valid ``Decimal``s but meaningless as money, and would poison every calculation.
    """
    with pytest.raises(InvalidInputError, match="original_principal must be a finite number"):
        validate_decimal(value=Decimal(value), name="original_principal")


# ---------------------------------------------------------------- validate_rounding_mode


@pytest.mark.parametrize("mode", sorted(money.ROUNDING_MODES))
def test_validate_rounding_mode_accepts_every_decimal_mode(mode: str) -> None:
    """Every rounding mode defined by the ``decimal`` module is accepted."""
    validate_rounding_mode(value=mode, name="rounding_mode")


@pytest.mark.parametrize("value", ["HALF_UP", "round_half_up", 0, None])
def test_validate_rounding_mode_rejects_anything_else(value: object) -> None:
    """Look-alike strings, numbers and ``None`` are refused as rounding modes.

    Why: A typo such as ``"HALF_UP"`` would otherwise fail later with a less helpful error.
    """
    with pytest.raises(InvalidInputError, match=r"rounding_mode must be one of .*ROUND_HALF_UP"):
        validate_rounding_mode(value=value, name="rounding_mode")
