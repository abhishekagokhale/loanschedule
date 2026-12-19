"""Input validators: check a value at the library's boundary and raise if it's invalid.

Every ``validate_…`` function follows the same contract:

- If the value is valid, it returns ``None`` and the caller carries on using its own value.
- If not, it raises :class:`~loanschedule.exceptions.InvalidInputError` whose message names
  the argument, states the value actually received, and shows the fix.
- It never converts or rounds the value. Yes/no questions are ``is_…`` functions instead.

:func:`validate_arguments` applies the same contract to every argument of a public function,
using the function's type annotations.

Internal module: users see only the error messages.
"""

import functools
import inspect
import types
import typing
from collections.abc import Callable
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Final, ParamSpec, TypeVar

from loanschedule.exceptions import InvalidInputError
from loanschedule.internal.money import RATE_DECIMAL_PLACES, ROUNDING_MODES, calculation_context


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
        >>> validate_decimal(value=Decimal("250_000.00"), name="original_principal")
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


def validate_principal(*, value: object, name: str) -> None:
    """Check that ``value`` is an amount borrowed: a ``Decimal`` greater than zero.

    Raises:
        InvalidInputError: If ``value`` isn't a finite ``Decimal`` (see :func:`validate_decimal`)
            or is zero or negative.

    Example:
        >>> validate_principal(value=Decimal("200_000.00"), name="original_principal")
        >>> validate_principal(value=Decimal("0"), name="original_principal")
        Traceback (most recent call last):
        ...
        loanschedule.exceptions.InvalidInputError: original_principal must be greater than 0, but received Decimal('0'). Use the amount borrowed, such as Decimal("200_000.00").
    """  # noqa: E501
    validate_decimal(value=value, name=name)
    assert isinstance(value, Decimal)
    if value <= 0:
        raise InvalidInputError(
            f"{name} must be greater than 0, but received {value!r}. "
            'Use the amount borrowed, such as Decimal("200_000.00").'
        )


def validate_rate(*, value: object, name: str) -> None:
    """Check that ``value`` is a yearly interest rate: a ``Decimal`` fraction of 0 or more.

    Trailing zeros don't count towards the decimal places, so ``Decimal("0.0450000000000")``
    is accepted.

    Raises:
        InvalidInputError: If ``value`` isn't a finite ``Decimal``, is negative, or has more
            than :data:`~loanschedule.internal.money.RATE_DECIMAL_PLACES` decimal places.

    Example:
        >>> validate_rate(value=Decimal("0.045"), name="annual_rate")
        >>> validate_rate(value=Decimal("0.04500000001"), name="annual_rate")
        Traceback (most recent call last):
        ...
        loanschedule.exceptions.InvalidInputError: annual_rate must have at most 10 decimal places, but received Decimal('0.04500000001'), which has 11. Round it first, for example with .quantize(Decimal("1E-10")).
    """  # noqa: E501
    validate_decimal(value=value, name=name)
    assert isinstance(value, Decimal)
    if value < 0:
        raise InvalidInputError(
            f"{name} must be 0 or more, but received {value!r}. "
            'Use a yearly rate as a fraction, such as Decimal("0.045") for 4.5%.'
        )
    exponent = value.normalize().as_tuple().exponent
    assert isinstance(exponent, int)
    if -exponent > RATE_DECIMAL_PLACES:
        raise InvalidInputError(
            f"{name} must have at most {RATE_DECIMAL_PLACES} decimal places, but received "
            f"{value!r}, which has {-exponent}. Round it first, for example with "
            f'.quantize(Decimal("1E-{RATE_DECIMAL_PLACES}")).'
        )


def validate_number_of_repayments(*, value: object, name: str) -> None:
    """Check that ``value`` is a number of repayments: a whole number (``int``) of 1 or more.

    Raises:
        InvalidInputError: If ``value`` isn't an ``int`` (``bool`` is refused too) or is below 1.

    Example:
        >>> validate_number_of_repayments(value=300, name="number_of_repayments")
        >>> validate_number_of_repayments(value=0, name="number_of_repayments")
        Traceback (most recent call last):
        ...
        loanschedule.exceptions.InvalidInputError: number_of_repayments must be 1 or more, but received 0. Use, for example, 300 for 25 years of monthly repayments.
    """  # noqa: E501
    if not isinstance(value, int) or isinstance(value, bool):
        raise InvalidInputError(
            f"{name} must be a whole number (int), but received {value!r} "
            f"({type(value).__name__}). Use, for example, 300 for 25 years of monthly repayments."
        )
    if value < 1:
        raise InvalidInputError(
            f"{name} must be 1 or more, but received {value!r}. "
            "Use, for example, 300 for 25 years of monthly repayments."
        )


def validate_date(*, value: object, name: str) -> None:
    """Check that ``value`` is a :class:`datetime.date` (and not a ``datetime``).

    Raises:
        InvalidInputError: If ``value`` isn't a ``date``. A ``datetime`` is refused because
            its time of day would be silently ignored.

    Example:
        >>> validate_date(value=date(2027, 1, 1), name="start_date")
        >>> validate_date(value="2027-01-01", name="start_date")
        Traceback (most recent call last):
        ...
        loanschedule.exceptions.InvalidInputError: start_date must be a date, but received '2027-01-01' (str). Use date(2027, 1, 1) instead.
    """  # noqa: E501
    if isinstance(value, date) and not isinstance(value, datetime):
        return
    problem = f"{name} must be a date, but received {value!r} ({type(value).__name__})."
    suggestion = value if isinstance(value, datetime) else parse_iso_date(text=value)
    if suggestion is None:
        raise InvalidInputError(f"{problem} Use a date such as date(2027, 1, 1).")
    raise InvalidInputError(
        f"{problem} Use date({suggestion.year}, {suggestion.month}, {suggestion.day}) instead."
    )


def parse_iso_date(*, text: object) -> date | None:
    """Return the date that ``text`` spells in ISO format (``YYYY-MM-DD``), or ``None``.

    Used only to suggest a fix in :func:`validate_date`'s error message.

    Example:
        >>> parse_iso_date(text="2027-01-31")
        datetime.date(2027, 1, 31)
        >>> parse_iso_date(text="31/01/2027") is None
        True
    """
    if not isinstance(text, str):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def validate_type(
    *, value: object, name: str, expected: type | tuple[type, ...], description: str, example: str
) -> None:
    """Check that ``value`` is an instance of ``expected``.

    Args:
        value: The value to check.
        name: The argument name, used in the error message.
        expected: The accepted type, or a tuple of accepted types.
        description: The expected type in words, e.g. ``"text (str)"``.
        example: A valid value to suggest, written as code, e.g. ``'"contractual"'``.

    Raises:
        InvalidInputError: If ``value`` isn't an instance of ``expected``.

    Example:
        >>> validate_type(value=7, name="scenario_label", expected=str,
        ...               description="text (str)", example='"contractual"')
        Traceback (most recent call last):
        ...
        loanschedule.exceptions.InvalidInputError: scenario_label must be text (str), but received 7 (int). Use, for example, "contractual".
    """  # noqa: E501
    if not isinstance(value, expected):
        raise InvalidInputError(
            f"{name} must be {description}, but received {value!r} ({type(value).__name__}). "
            f"Use, for example, {example}."
        )


Parameters = ParamSpec("Parameters")
Result = TypeVar("Result")

ARGUMENT_EXAMPLES: Final = {
    "Loan": (
        "Loan(original_principal=..., annual_rate=..., number_of_repayments=..., start_date=...)"
    ),
    "Schedule": "build_schedule(loan)",
}
"""How to make each public record, by class name: the fix suggested in error messages. Kept as
text, so internal code doesn't import public classes."""


def validate_arguments(function: Callable[Parameters, Result]) -> Callable[Parameters, Result]:
    """Check every argument of ``function`` against its type annotation, each time it's called.

    The annotations are read once, when the decorated function is defined. Type checkers and
    editors still see the function's own signature.

    Raises:
        InvalidInputError: When the function is called with an argument of the wrong type. The
            message names the argument, states the value received, and shows the fix.
        TypeError: When the function is defined, if a parameter has no annotation, or one that
            ``isinstance`` can't check: anything but a class or a union of classes.

    Example:
        >>> @validate_arguments
        ... def describe(count: int) -> str:
        ...     return f"{count} repayments"
        >>> describe(300)
        '300 repayments'
        >>> describe("300")
        Traceback (most recent call last):
        ...
        loanschedule.exceptions.InvalidInputError: count must be an int, but received '300' (str). Use, for example, an int.
    """  # noqa: E501
    signature = inspect.signature(function)
    hints = typing.get_type_hints(function)
    checks = {
        name: argument_check(name=name, annotation=hints.get(name)) for name in signature.parameters
    }

    @functools.wraps(function)
    def checked(*args: Parameters.args, **kwargs: Parameters.kwargs) -> Result:
        for name, value in signature.bind(*args, **kwargs).arguments.items():
            expected, description, example = checks[name]
            validate_type(
                value=value, name=name, expected=expected, description=description, example=example
            )
        return function(*args, **kwargs)

    return checked


def argument_check(*, name: str, annotation: object) -> tuple[tuple[type, ...], str, str]:
    """Return what :func:`validate_type` needs for one parameter: the classes, in words, an example.

    Raises:
        TypeError: If ``annotation`` isn't a class or a union of classes.

    Example:
        >>> argument_check(name="loan_id", annotation=str | None)
        ((<class 'str'>, <class 'NoneType'>), 'a str or None', 'a str')
    """
    if isinstance(annotation, type) and annotation is not typing.Any:
        classes: tuple[type, ...] = (annotation,)
    elif typing.get_origin(annotation) in (typing.Union, types.UnionType) and all(
        isinstance(member, type) for member in typing.get_args(annotation)
    ):
        classes = typing.get_args(annotation)
    else:
        raise TypeError(
            f"validate_arguments can't check parameter {name!r}: its annotation is "
            f"{annotation!r}, which isn't a class or a union of classes. Annotate it with a "
            "class such as Loan, or check the argument inside the function instead."
        )
    description = " or ".join(
        "None" if cls is type(None) else with_article(cls.__name__) for cls in classes
    )
    first = next(cls for cls in classes if cls is not type(None))
    example = ARGUMENT_EXAMPLES.get(first.__name__, with_article(first.__name__))
    return classes, description, example


def with_article(name: str) -> str:
    """Return ``name`` after "a" or "an", e.g. ``a Loan``, ``an int``.

    Example:
        >>> with_article("Loan"), with_article("int")
        ('a Loan', 'an int')
    """
    return f"{'an' if name[0].lower() in 'aeiou' else 'a'} {name}"
