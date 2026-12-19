"""Tests for the exception hierarchy in ``loanschedule.exceptions``."""

import pytest

import loanschedule
from loanschedule import CalculationError, InvalidInputError, LoanScheduleError

ALL_ERRORS = [InvalidInputError, CalculationError]


@pytest.mark.parametrize("error_class", ALL_ERRORS)
def test_exception_hierarchy(error_class: type[LoanScheduleError]) -> None:
    """Each exception has exactly one parent, ``LoanScheduleError``.

    Why: Users catch every library error with ``except LoanScheduleError``, and each error is
    distinct from Python's built-in exceptions, so it can't be mistaken for a bug elsewhere.
    """
    assert error_class.__bases__ == (LoanScheduleError,)


@pytest.mark.parametrize("error_class", [LoanScheduleError, *ALL_ERRORS])
def test_errors_are_exported_from_the_package(error_class: type[LoanScheduleError]) -> None:
    """Every exception is importable directly from ``loanschedule``.

    Why: Users shouldn't need to know internal module paths to catch errors.
    """
    assert error_class.__name__ in loanschedule.__all__
    assert getattr(loanschedule, error_class.__name__) is error_class
