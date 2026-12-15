"""Exceptions raised by loanschedule.

Every exception the library raises on purpose derives from :class:`LoanScheduleError`, so one
``except`` clause catches them all:

    >>> from loanschedule import LoanScheduleError
    >>> try:
    ...     raise InvalidInputError(
    ...         "original_principal must be greater than zero, but received Decimal('-5')."
    ...     )
    ... except LoanScheduleError as error:
    ...     print(f"Not built: {error}")
    Not built: original_principal must be greater than zero, but received Decimal('-5').

Every message states what was expected, the value actually received, and how to fix it.
Errors carry extra context as notes (:meth:`BaseException.add_note`), which Python shows
underneath the message in tracebacks, for example the repayment number involved.
See ``docs/guides/exceptions.md`` for what each exception means and what to do about it.
"""

__all__ = [
    "CalculationError",
    "InvalidInputError",
    "LoanScheduleError",
]


class LoanScheduleError(Exception):
    """Base class for every exception raised deliberately by loanschedule.

    Catch this to handle any problem reported by the library, while letting unrelated
    Python errors (bugs in your own code, for example) propagate as usual.

    Example:
        >>> issubclass(InvalidInputError, LoanScheduleError)
        True
    """


class InvalidInputError(LoanScheduleError, ValueError):
    """An input value is invalid: wrong type, out of range, or not a valid amount.

    Raised when a ``Loan`` is created with an invalid input, or, rarely, by ``build_schedule`` when
    a valid loan can't be repaid as requested. The message names the problem, the value received,
    and the fix. It is also a :class:`ValueError`, so existing ``except ValueError`` handlers
    still work.

    Example:
        >>> error = InvalidInputError("annual_rate must be a Decimal, but received 0.045 (float).")
        >>> isinstance(error, ValueError)
        True
    """


class CalculationError(LoanScheduleError):
    """An internal consistency check failed while building a schedule.

    The library checks its own arithmetic, for example that every row balances and that the
    closing balance of the last repayment is what the loan's terms require. This error means
    one of those checks failed, which points to a bug in loanschedule rather than in your
    inputs. Please report it with the inputs used.

    Example:
        >>> raise CalculationError(
        ...     "Repayment 12 doesn't balance: expected a closing balance of 199276.68, "
        ...     "but calculated 199276.67."
        ... )
        Traceback (most recent call last):
        ...
        loanschedule.exceptions.CalculationError: Repayment 12 doesn't balance: expected a closing balance of 199276.68, but calculated 199276.67.
    """  # noqa: E501
