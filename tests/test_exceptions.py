"""Tests for the exception hierarchy in ``loanschedule.exceptions``."""

import pytest

import loanschedule
from loanschedule import CalculationError, ComponentError, InvalidInputError, LoanScheduleError

ALL_ERRORS = [InvalidInputError, ComponentError, CalculationError]


@pytest.mark.parametrize("error_class", ALL_ERRORS)
def test_every_error_is_a_loanschedule_error(error_class: type[LoanScheduleError]) -> None:
    """Each specific exception is caught by ``except LoanScheduleError``.

    Why: Users rely on one base class to handle every deliberate library error.
    """
    with pytest.raises(LoanScheduleError):
        raise error_class("problem")


def test_invalid_input_is_also_a_value_error() -> None:
    """``InvalidInputError`` is caught by ``except ValueError``.

    Why: Bad inputs are conventionally ValueErrors; existing handlers keep working.
    """
    with pytest.raises(ValueError, match="bad input"):
        raise InvalidInputError("bad input")


@pytest.mark.parametrize("error_class", [ComponentError, CalculationError])
def test_other_errors_are_not_value_errors(error_class: type[LoanScheduleError]) -> None:
    """``ComponentError`` and ``CalculationError`` are not ValueErrors.

    Why: They have different causes and fixes, so ``except ValueError`` mustn't swallow them.
    """
    assert not issubclass(error_class, ValueError)


def test_library_errors_are_distinct_from_python_errors() -> None:
    """Ordinary Python errors such as ``TypeError`` are not ``LoanScheduleError``s.

    Why: Otherwise ``except LoanScheduleError`` would hide genuine bugs in users' code.
    """
    assert not issubclass(TypeError, LoanScheduleError)
    assert issubclass(LoanScheduleError, Exception)


def test_component_error_keeps_the_original_exception() -> None:
    """A ``ComponentError`` raised from a component's own exception keeps it as ``__cause__``.

    Why: Without the cause, users can't see what went wrong inside their component.
    """

    def failing_component() -> None:
        raise ZeroDivisionError("division by zero")

    def call_component() -> None:
        try:
            failing_component()
        except ZeroDivisionError as exc:
            raise ComponentError("MyStrategy.repayment() raised an exception.") from exc

    with pytest.raises(ComponentError) as caught:
        call_component()

    assert isinstance(caught.value.__cause__, ZeroDivisionError)


def test_errors_carry_context_as_notes() -> None:
    """Notes added to an error are kept separately from its main message.

    Why: Notes carry context (component, repayment number) without cluttering the message.
    """
    error = ComponentError("MyStrategy.repayment() returned a float; expected Decimal.")
    error.add_note("Component: MyStrategy")
    error.add_note("Repayment number: 7")

    assert error.__notes__ == ["Component: MyStrategy", "Repayment number: 7"]
    assert str(error) == "MyStrategy.repayment() returned a float; expected Decimal."


@pytest.mark.parametrize("error_class", [LoanScheduleError, *ALL_ERRORS])
def test_errors_are_exported_from_the_package(error_class: type[LoanScheduleError]) -> None:
    """Every exception is importable directly from ``loanschedule``.

    Why: Users shouldn't need to know internal module paths to catch errors.
    """
    assert error_class.__name__ in loanschedule.__all__
    assert getattr(loanschedule, error_class.__name__) is error_class
