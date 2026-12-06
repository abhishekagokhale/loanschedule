"""Input validators: check a value at the library's boundary and raise if it's invalid.

Every ``validate_…`` function follows the same contract:

- If the value is valid, it returns ``None`` and the caller carries on using its own value.
- If not, it raises :class:`~loanschedule.exceptions.InvalidInputError` whose message names
  the argument, states the value actually received, and shows the fix.
- It never converts or rounds the value. Yes/no questions are ``is_…`` functions instead.

Internal module: users see only the error messages.
"""

from decimal import Decimal, InvalidOperation

from loanschedule.exceptions import InvalidInputError
from loanschedule.internal.money import ROUNDING_MODES, calculation_context


def validate_decimal(*, value: object, name: str) -> None:
    """Check that ``value`` is a finite :class:`~decimal.Decimal`.

    Money and rates must be ``Decimal``: floats can't represent amounts such as 0.1 exactly,
    and ints and strings are refused so every amount is written the same, explicit way.

    Args:
        value: The value to check.
        name: The argument name, used in the error message.

    Raises:
        InvalidInputError: If ``value`` is not a ``Decimal``, or is NaN or infinite. The
            message names the argument, states the value received, and shows the fix.

    Example:
        >>> validate_decimal(value=Decimal("250000.00"), name="original_principal")
        >>> validate_decimal(value=0.045, name="annual_rate")
        Traceback (most recent call last):
        ...
        loanschedule.exceptions.InvalidInputError: annual_rate must be a Decimal, but received 0.045 (float). Floats can't represent most decimal amounts exactly. Use Decimal("0.045") instead.
    """  # noqa: E501
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise InvalidInputError(
                f"{name} must be a finite number, but received {value!r}. "
                'Use an ordinary amount such as Decimal("100.00").'
            )
        return
    problem = f"{name} must be a Decimal, but received {value!r} ({type(value).__name__})."
    if isinstance(value, bool):
        raise InvalidInputError(f'{problem} Use an amount such as Decimal("100.00").')
    if isinstance(value, float):
        raise InvalidInputError(
            f"{problem} Floats can't represent most decimal amounts exactly. "
            f'Use Decimal("{value!r}") instead.'
        )
    if isinstance(value, int) or (isinstance(value, str) and is_plain_number(text=value)):
        raise InvalidInputError(f'{problem} Use Decimal("{value}") instead.')
    if isinstance(value, str):
        raise InvalidInputError(
            f'{problem} Use a plain number such as Decimal("100.00"), without % signs, '
            "commas or currency symbols."
        )
    raise InvalidInputError(f'{problem} Use an amount such as Decimal("100.00").')


def is_plain_number(*, text: str) -> bool:
    """Return whether ``text`` is a finite number that ``Decimal(text)`` would accept.

    Used to decide whether ``Use Decimal("…")`` is a valid suggestion for a string input.

    Example:
        >>> is_plain_number(text="0.045")
        True
        >>> is_plain_number(text="4.5%")
        False
    """
    with calculation_context():
        try:
            return Decimal(text).is_finite()
        except InvalidOperation:
            return False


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
        loanschedule.exceptions.InvalidInputError: rounding_mode must be one of the decimal module's rounding modes, but received 'HALF_UP'. Use, for example, decimal.ROUND_HALF_UP.
    """  # noqa: E501
    if isinstance(value, str) and value in ROUNDING_MODES:
        return
    raise InvalidInputError(
        f"{name} must be one of the decimal module's rounding modes, but received {value!r}. "
        "Use, for example, decimal.ROUND_HALF_UP."
    )
