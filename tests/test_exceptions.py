"""Tests for the exception hierarchy in ``loanschedule.exceptions``."""

import pytest

import loanschedule
from loanschedule import CalculationError, ComponentError, InvalidInputError, LoanScheduleError

ALL_ERRORS = [InvalidInputError, ComponentError, CalculationError]


@pytest.mark.parametrize(
    ("error_class", "is_value_error"),
    [(InvalidInputError, True), (ComponentError, False), (CalculationError, False)],
)
def test_exception_hierarchy(error_class: type[LoanScheduleError], is_value_error: bool) -> None:
    """Each exception is a ``LoanScheduleError``; only ``InvalidInputError`` is also a ValueError.

    Why: Users catch all library errors with ``except LoanScheduleError``, and existing
    ``except ValueError`` handlers must catch bad inputs but not component or calculation
    failures, which have different causes and fixes.
    """
    assert issubclass(error_class, LoanScheduleError)
    assert issubclass(error_class, ValueError) is is_value_error


@pytest.mark.parametrize("error_class", [LoanScheduleError, *ALL_ERRORS])
def test_errors_are_exported_from_the_package(error_class: type[LoanScheduleError]) -> None:
    """Every exception is importable directly from ``loanschedule``.

    Why: Users shouldn't need to know internal module paths to catch errors.
    """
    assert error_class.__name__ in loanschedule.__all__
    assert getattr(loanschedule, error_class.__name__) is error_class
