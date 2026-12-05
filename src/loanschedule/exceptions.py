"""Exceptions raised by loanschedule.

Every exception the library raises on purpose derives from :class:`LoanScheduleError`, so one
``except`` clause catches them all:

    >>> from loanschedule import LoanScheduleError
    >>> try:
    ...     raise InvalidInputError("original_principal must be greater than zero.")
    ... except LoanScheduleError as error:
    ...     print(f"Could not build the schedule: {error}")
    Could not build the schedule: original_principal must be greater than zero.

Errors carry extra context as notes (:meth:`BaseException.add_note`), which Python shows
underneath the message in tracebacks, for example the component and repayment number involved.
See ``docs/guides/errors.md`` for what each exception means and what to do about it.
"""

__all__ = [
    "CalculationError",
    "ComponentError",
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

    Raised before any calculation starts. The message names the argument and how to fix it.
    It is also a :class:`ValueError`, so existing ``except ValueError`` handlers still work.

    Example:
        >>> error = InvalidInputError('annual_rate must be a Decimal. Use Decimal("0.045").')
        >>> isinstance(error, ValueError)
        True
    """


class ComponentError(LoanScheduleError):
    """A component (rate path, interest convention or amortization strategy) broke its contract.

    Raised when a component is the wrong kind of object, returns a value of the wrong type or
    range, or raises an exception of its own. In the last case the original exception is kept
    as ``__cause__``. Notes name the component and the repayment number involved.

    Example:
        >>> error = ComponentError("FixedPrincipal.repayment() returned a float; expected Decimal.")
        >>> error.add_note("Repayment number: 7")
        >>> error.__notes__
        ['Repayment number: 7']
    """


class CalculationError(LoanScheduleError):
    """An internal consistency check failed while building a schedule.

    The library checks its own arithmetic, for example that every row balances and that the
    final balance is exactly zero. This error means one of those checks failed, which points
    to a bug in loanschedule rather than in your inputs. Please report it with the inputs used.

    Example:
        >>> raise CalculationError("Final balance is 0.01, expected 0.00.")
        Traceback (most recent call last):
        ...
        loanschedule.exceptions.CalculationError: Final balance is 0.01, expected 0.00.
    """
