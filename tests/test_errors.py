"""Tests for the exception hierarchy in ``loanschedule.errors``."""

import pytest

import loanschedule
from loanschedule import CalculationError, ComponentError, InvalidInputError, LoanScheduleError

ALL_ERRORS = [InvalidInputError, ComponentError, CalculationError]


@pytest.mark.parametrize("error_class", ALL_ERRORS)
def test_every_error_is_a_loanschedule_error(error_class: type[LoanScheduleError]) -> None:
    """One ``except LoanScheduleError`` catches everything the library raises on purpose."""
    with pytest.raises(LoanScheduleError):
        raise error_class("problem")


def test_invalid_input_is_also_a_value_error() -> None:
    """Existing ``except ValueError`` handlers keep working for bad inputs."""
    with pytest.raises(ValueError, match="bad input"):
        raise InvalidInputError("bad input")


@pytest.mark.parametrize("error_class", [ComponentError, CalculationError])
def test_other_errors_are_not_value_errors(error_class: type[LoanScheduleError]) -> None:
    """Only input problems are ValueErrors; component and calculation failures are distinct."""
    assert not issubclass(error_class, ValueError)


def test_library_errors_are_distinct_from_python_errors() -> None:
    """A bug elsewhere (e.g. a TypeError) is not mistaken for a loanschedule error."""
    assert not issubclass(TypeError, LoanScheduleError)
    assert issubclass(LoanScheduleError, Exception)


def test_component_error_keeps_the_original_exception() -> None:
    """When a user's component raises, the original exception is kept as ``__cause__``."""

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
    """Notes record which component and repayment were involved, under the main message."""
    error = ComponentError("MyStrategy.repayment() returned a float; expected Decimal.")
    error.add_note("Component: MyStrategy")
    error.add_note("Repayment number: 7")

    assert error.__notes__ == ["Component: MyStrategy", "Repayment number: 7"]
    assert str(error) == "MyStrategy.repayment() returned a float; expected Decimal."


@pytest.mark.parametrize("error_class", [LoanScheduleError, *ALL_ERRORS])
def test_errors_are_exported_from_the_package(error_class: type[LoanScheduleError]) -> None:
    assert error_class.__name__ in loanschedule.__all__
    assert getattr(loanschedule, error_class.__name__) is error_class
