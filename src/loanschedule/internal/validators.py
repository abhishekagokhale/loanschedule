"""Input validators: check a value at the library's boundary and raise if it's invalid.

Every ``validate_…`` function follows the same contract:

- If the value is valid, it returns ``None`` and the caller carries on using its own value.
- If not, it raises :class:`~loanschedule.exceptions.InvalidInputError` whose message names
  the argument, says what is wrong, and shows the fix.
- It never converts or rounds the value. Yes/no questions are ``is_…`` functions instead
  (for example :func:`loanschedule.internal.money.is_whole_pence`).

Internal module: users see only the error messages.
"""

from decimal import Decimal

from loanschedule.exceptions import InvalidInputError
from loanschedule.internal.money import ROUNDING_MODES


def validate_decimal(*, value: object, name: str) -> None:
    """Check that ``value`` is a finite :class:`~decimal.Decimal`.

    Money and rates must be ``Decimal``: floats can't represent amounts such as 0.1 exactly,
    and ints and strings are refused so every amount is written the same, explicit way.

    Args:
        value: The value to check.
        name: The argument name, used in the error message.

    Raises:
        InvalidInputError: If ``value`` is not a ``Decimal``, or is NaN or infinite. The
            message names the argument and shows the fix.

    Example:
        >>> validate_decimal(value=Decimal("250000.00"), name="original_principal")
        >>> validate_decimal(value=0.045, name="annual_rate")
        Traceback (most recent call last):
        ...
        loanschedule.exceptions.InvalidInputError: annual_rate must be a Decimal, not a float: floats can't represent most decimal amounts exactly. Use Decimal("0.045") instead.
    """  # noqa: E501
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise InvalidInputError(
                f"{name} must be a finite number, not {value}. "
                'Use an ordinary amount such as Decimal("100.00").'
            )
        return
    if isinstance(value, bool):
        raise InvalidInputError(
            f'{name} must be a Decimal, not a bool. Use an amount such as Decimal("100.00").'
        )
    if isinstance(value, float):
        raise InvalidInputError(
            f"{name} must be a Decimal, not a float: floats can't represent most decimal "
            f'amounts exactly. Use Decimal("{value!r}") instead.'
        )
    if isinstance(value, int | str):
        raise InvalidInputError(
            f'{name} must be a Decimal, not {type(value).__name__}. Use Decimal("{value}") instead.'
        )
    raise InvalidInputError(
        f"{name} must be a Decimal, not {type(value).__name__}. "
        'Use an amount such as Decimal("100.00").'
    )


def validate_rounding_mode(*, value: object, name: str) -> None:
    """Check that ``value`` is one of the :mod:`decimal` module's rounding modes.

    Raises:
        InvalidInputError: If ``value`` isn't a rounding mode such as ``decimal.ROUND_HALF_UP``.

    Example:
        >>> from decimal import ROUND_HALF_UP
        >>> validate_rounding_mode(value=ROUND_HALF_UP, name="rounding_mode")
        >>> validate_rounding_mode(value="HALF_UP", name="rounding_mode")
        Traceback (most recent call last):
        ...
        loanschedule.exceptions.InvalidInputError: rounding_mode must be one of the decimal module's rounding modes, not 'HALF_UP'. Use, for example, decimal.ROUND_HALF_UP.
    """  # noqa: E501
    if isinstance(value, str) and value in ROUNDING_MODES:
        return
    raise InvalidInputError(
        f"{name} must be one of the decimal module's rounding modes, not {value!r}. "
        "Use, for example, decimal.ROUND_HALF_UP."
    )
