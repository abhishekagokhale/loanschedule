"""Money handling: Decimal-only amounts in pounds sterling, rounded to the penny.

Every calculation in the library runs inside :func:`calculation_context`, a fixed decimal
context, so results never depend on the caller's global :mod:`decimal` settings.

Internal module: see ``docs/guides/money-and-precision.md`` for the user-facing rules and
decision record 0007 for the reasoning. Input checks are in ``internal/validators.py``.
"""

from contextlib import AbstractContextManager
from decimal import (
    ROUND_05UP,
    ROUND_CEILING,
    ROUND_DOWN,
    ROUND_FLOOR,
    ROUND_HALF_DOWN,
    ROUND_HALF_EVEN,
    ROUND_HALF_UP,
    ROUND_UP,
    Context,
    Decimal,
    DivisionByZero,
    InvalidOperation,
    Overflow,
    localcontext,
)
from typing import Final

CURRENCY: Final = "GBP"
"""The only currency supported in v0.1."""

PENNY: Final = Decimal("0.01")
"""The smallest unit of money: amounts are rounded to this."""

DEFAULT_ROUNDING: Final = ROUND_HALF_UP
"""Rounding rule for money: halves round away from zero (1.005 → 1.01, -1.005 → -1.01)."""

PRECISION: Final = 28
"""Significant digits used for intermediate arithmetic, before rounding to the penny."""

ROUNDING_MODES: Final = frozenset(
    {
        ROUND_05UP,
        ROUND_CEILING,
        ROUND_DOWN,
        ROUND_FLOOR,
        ROUND_HALF_DOWN,
        ROUND_HALF_EVEN,
        ROUND_HALF_UP,
        ROUND_UP,
    }
)
"""The rounding modes accepted by the standard library's :mod:`decimal` module."""


def calculation_context() -> AbstractContextManager[Context]:
    """Return a context manager that fixes decimal settings for library arithmetic.

    Inside it, precision, intermediate rounding and error trapping are always the same,
    whatever the caller has set globally with :func:`decimal.getcontext`.

    Example:
        >>> import decimal
        >>> decimal.getcontext().prec = 3          # a caller's unusual global setting
        >>> with calculation_context():
        ...     Decimal("200000") / Decimal("3")
        Decimal('66666.66666666666666666666667')
        >>> decimal.getcontext().prec = 28         # restore the default
    """
    return localcontext(
        Context(
            prec=PRECISION,
            rounding=ROUND_HALF_EVEN,
            traps=[InvalidOperation, DivisionByZero, Overflow],
        )
    )


def round_money(*, amount: Decimal, rounding: str = DEFAULT_ROUNDING) -> Decimal:
    """Round an amount to the nearest penny.

    Args:
        amount: A finite ``Decimal`` amount in pounds.
        rounding: A :mod:`decimal` rounding mode. Defaults to ``ROUND_HALF_UP``.

    Example:
        >>> round_money(amount=Decimal("1.005"))
        Decimal('1.01')
        >>> round_money(amount=Decimal("-1.005"))
        Decimal('-1.01')
        >>> round_money(amount=Decimal("1.005"), rounding=ROUND_HALF_EVEN)
        Decimal('1.00')
        >>> round_money(amount=Decimal("750"))
        Decimal('750.00')
    """
    with calculation_context():
        return amount.quantize(PENNY, rounding=rounding)


def is_whole_pence(*, amount: Decimal) -> bool:
    """Return whether a finite amount is an exact number of pence.

    Trailing zeros don't matter: ``10.100`` is 10 pounds and 10 pence.

    Example:
        >>> is_whole_pence(amount=Decimal("10.10"))
        True
        >>> is_whole_pence(amount=Decimal("10.100"))
        True
        >>> is_whole_pence(amount=Decimal("10.101"))
        False
    """
    with calculation_context():
        return amount == amount.quantize(PENNY)
