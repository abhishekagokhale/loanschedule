"""Tests for the input validators in ``loanschedule.internal.validators``.

Error messages are matched in full with ``pytest.raises(..., match=...)``, so each test checks
the argument name, the value received and the suggested fix together. Valid inputs and the
``"HALF_UP"`` typo also appear in the module's doctests.
"""

import re
from collections.abc import Callable
from decimal import Decimal
from typing import Any, cast

import pytest

import loanschedule
from loanschedule import InvalidInputError
from loanschedule.internal import money
from loanschedule.internal.validators import (
    validate_arguments,
    validate_decimal,
    validate_rounding_mode,
)


@pytest.mark.parametrize(
    ("value", "expected_message"),
    [
        (
            0.045,
            "annual_rate must be a Decimal, but received 0.045 (float). Floats can't represent "
            'most decimal amounts exactly. Use Decimal("0.045") instead.',
        ),
        (
            250_000,
            "annual_rate must be a Decimal, but received 250000 (int). "
            'Use Decimal("250000") instead.',
        ),
        (
            "250000.00",
            "annual_rate must be a Decimal, but received '250000.00' (str). "
            'Use Decimal("250000.00") instead.',
        ),
        (
            "4.5%",
            "annual_rate must be a Decimal, but received '4.5%' (str). Use a plain number "
            'such as Decimal("100.00"), without % signs, commas or currency symbols.',
        ),
        (
            "1,000.00",
            "annual_rate must be a Decimal, but received '1,000.00' (str). Use a plain number "
            'such as Decimal("100.00"), without % signs, commas or currency symbols.',
        ),
        (
            True,
            "annual_rate must be a Decimal, but received True (bool). "
            'Use an amount such as Decimal("100.00").',
        ),
        (
            None,
            "annual_rate must be a Decimal, but received None (NoneType). "
            'Use an amount such as Decimal("100.00").',
        ),
    ],
)
def test_validate_decimal_message_states_the_received_value_and_the_fix(
    value: object, expected_message: str
) -> None:
    """Each wrong type is refused with the argument name, the value received, its type and the fix.

    Why: Users must see exactly what they passed and how to correct it, without a debugger.
    A string is only suggested back as ``Decimal("…")`` when that would work, so ``"4.5%"``
    and ``"1,000.00"`` get a plain-number hint instead.
    ``True`` is checked because Python treats it as the int 1, so it could otherwise slip through.
    """
    with pytest.raises(InvalidInputError, match=f"^{re.escape(expected_message)}$"):
        validate_decimal(value=value, name="annual_rate")


@pytest.mark.parametrize("value", ["NaN", "sNaN", "Infinity", "-Infinity"])
def test_validate_decimal_rejects_nan_and_infinity_and_states_the_value(value: str) -> None:
    """NaN, signalling NaN and ±Infinity are refused as not finite, showing the value received.

    Why: They are valid ``Decimal``s but meaningless as money, and would poison every calculation.
    """
    expected = (
        f"original_principal must be a finite number, but received {Decimal(value)!r}. "
        'Use an ordinary amount such as Decimal("100.00").'
    )
    with pytest.raises(InvalidInputError, match=f"^{re.escape(expected)}$"):
        validate_decimal(value=Decimal(value), name="original_principal")


@pytest.mark.parametrize("mode", sorted(money.ROUNDING_MODES))
def test_validate_rounding_mode_accepts_every_decimal_mode(mode: str) -> None:
    """Every rounding mode defined by the ``decimal`` module is accepted."""
    validate_rounding_mode(value=mode, name="rounding_mode")


@pytest.mark.parametrize("value", ["HALF_UP", "round_half_up", 0, None])
def test_validate_rounding_mode_rejects_anything_else_and_states_the_value(value: object) -> None:
    """Look-alike strings, numbers and ``None`` are refused, showing the value received and the fix.

    Why: A typo such as ``"HALF_UP"`` would otherwise fail later with a less helpful error.
    """
    expected = (
        "rounding_mode must be one of the decimal module's rounding modes, "
        f"but received {value!r}. Use, for example, decimal.ROUND_HALF_UP."
    )
    with pytest.raises(InvalidInputError, match=f"^{re.escape(expected)}$"):
        validate_rounding_mode(value=value, name="rounding_mode")


LOAN_EXAMPLE = (
    "Loan(original_principal=..., annual_rate=..., number_of_repayments=..., start_date=...)"
)
SCHEDULE_EXAMPLE = "build_schedule(loan)"


@pytest.mark.parametrize(
    ("function", "parameter", "record", "example"),
    [
        (loanschedule.build_schedule, "loan", "Loan", LOAN_EXAMPLE),
        (loanschedule.due_dates, "loan", "Loan", LOAN_EXAMPLE),
        (loanschedule.maturity_date, "loan", "Loan", LOAN_EXAMPLE),
        (loanschedule.term_years, "loan", "Loan", LOAN_EXAMPLE),
        (loanschedule.total_interest, "schedule", "Schedule", SCHEDULE_EXAMPLE),
        (loanschedule.total_repaid, "schedule", "Schedule", SCHEDULE_EXAMPLE),
        (loanschedule.to_columns, "schedule", "Schedule", SCHEDULE_EXAMPLE),
    ],
    ids=lambda value: getattr(value, "__name__", None),
)
@pytest.mark.parametrize(
    ("value", "received"),
    [
        (None, "None (NoneType)"),
        ("LOAN-001", "'LOAN-001' (str)"),
        (200_000, "200000 (int)"),
        (200_000.0, "200000.0 (float)"),
    ],
)
def test_public_functions_refuse_an_argument_of_the_wrong_type(
    function: Callable[..., object],
    parameter: str,
    record: str,
    example: str,
    value: object,
    received: str,
) -> None:
    """Every public function refuses ``None``, text or a number in place of its record.

    Why: Without the check, the mistake would surface as a confusing ``AttributeError`` from
    inside the library. The message says what was received and how to make the right record.
    """
    message = (
        f"{parameter} must be a {record}, but received {received}. Use, for example, {example}."
    )
    with pytest.raises(InvalidInputError, match=f"^{re.escape(message)}$"):
        function(value)


def test_validate_arguments_checks_unions_including_none() -> None:
    """An argument annotated ``str | None`` accepts text or ``None``, and refuses anything else.

    Why: Optional arguments are common, and the message must list both accepted types.
    """

    @validate_arguments
    def label(text: str | None) -> str:
        return text or "contractual"

    assert label(None) == "contractual"
    assert label("rates +2%") == "rates +2%"
    message = "text must be a str or None, but received 1 (int). Use, for example, a str."
    with pytest.raises(InvalidInputError, match=f"^{re.escape(message)}$"):
        label(cast(Any, 1))


def untyped(value):  # type: ignore[no-untyped-def]
    """Stand-in: a function with no annotation, which ``validate_arguments`` can't check."""
    return value


def generic(values: tuple[int, ...]) -> int:
    """Stand-in: a function whose annotation ``isinstance`` can't check."""
    return len(values)


def anything(value: Any) -> object:
    """Stand-in: a function annotated with ``Any``, which says nothing to check."""
    return value


@pytest.mark.parametrize(
    ("function", "parameter", "annotation"),
    [
        (untyped, "value", "None"),
        (generic, "values", "tuple[int, ...]"),
        (anything, "value", "typing.Any"),
    ],
    ids=["no annotation", "generic", "Any"],
)
def test_validate_arguments_refuses_annotations_it_cannot_check(
    function: Callable[..., object], parameter: str, annotation: str
) -> None:
    """Decorating a function whose parameter it can't check raises ``TypeError`` straight away.

    Why: Skipping such a parameter silently would leave it unchecked without anyone knowing.
    Failing when the module loads makes the gap impossible to miss.
    """
    message = (
        f"validate_arguments can't check parameter '{parameter}': its annotation is {annotation}, "
        "which isn't a class or a union of classes. Annotate it with a class such as Loan, or "
        "check the argument inside the function instead."
    )
    with pytest.raises(TypeError, match=f"^{re.escape(message)}$"):
        validate_arguments(function)
