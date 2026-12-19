"""Tests for the internal calculation steps in ``loanschedule.internal.calculation``.

The whole-schedule tests, including the known answer, are in ``tests/test_schedule.py``.
"""

import re
from decimal import Decimal

import pytest

from loanschedule import CalculationError
from loanschedule.internal.calculation import (
    check_final_balance,
    check_repayment_adds_up,
    equal_repayment,
)
from loanschedule.internal.money import ZERO_AMOUNT


@pytest.mark.parametrize(
    ("principal", "annual_rate", "number_of_repayments", "expected"),
    [
        (Decimal("200_000.00"), Decimal("0.045"), 300, Decimal("1_111.66")),
        (Decimal("150_000.00"), Decimal("0.0399"), 360, Decimal("715.26")),
        (Decimal("25_000.00"), Decimal("0.069"), 60, Decimal("493.85")),
        (Decimal("10_000.00"), Decimal("0.12"), 12, Decimal("888.49")),
        (Decimal("500_000.00"), Decimal("0.0525"), 240, Decimal("3_369.22")),
        (Decimal("1_000.00"), Decimal("0.15"), 3, Decimal("341.70")),
    ],
)
def test_equal_repayment_matches_excel_pmt(
    principal: Decimal, annual_rate: Decimal, number_of_repayments: int, expected: Decimal
) -> None:
    """The equal repayment equals ``ROUND(PMT(rate/12, n, -principal), 2)`` for monthly loans.

    Why: Users check schedules against Excel. Expected values were calculated with ``PMT`` in a
    spreadsheet, not with this library.
    """
    repayment = equal_repayment(
        principal=principal,
        periodic_rate=annual_rate / 12,
        number_of_repayments=number_of_repayments,
    )
    assert repayment == expected


@pytest.mark.parametrize(
    ("figures", "expected_message"),
    [
        (
            {"amount": Decimal("1_111.67")},
            "Repayment 1 doesn't add up: expected a repayment of 1111.66 (interest plus "
            "principal), but calculated 1111.67.",
        ),
        (
            {"closing_balance": Decimal("199_638.33")},
            "Repayment 1 doesn't balance: expected a closing balance of 199638.34, "
            "but calculated 199638.33.",
        ),
    ],
)
def test_row_that_does_not_add_up_raises_calculation_error(
    figures: dict[str, Decimal], expected_message: str
) -> None:
    """A row whose repayment or closing balance is a penny out raises ``CalculationError``.

    Why: These checks are the safety net that stops a library bug producing a wrong schedule
    silently. They can't fail through the public interface, so they are tested directly.
    """
    row = {
        "opening_balance": Decimal("200_000.00"),
        "amount": Decimal("1_111.66"),
        "interest_paid": Decimal("750.00"),
        "interest_capitalised": ZERO_AMOUNT,
        "principal_repaid": Decimal("361.66"),
        "closing_balance": Decimal("199_638.34"),
    } | figures
    with pytest.raises(CalculationError, match=f"^{re.escape(expected_message)}$"):
        check_repayment_adds_up(repayment_number=1, **row)


def test_wrong_final_balance_raises_calculation_error() -> None:
    """A schedule ending a penny away from the expected final balance raises ``CalculationError``.

    Why: Guarantees a fully repaid loan really ends at 0.00, whatever happened in between.
    """
    message = (
        "The schedule doesn't end at the expected balance: expected 0.00, "
        "but the last closing balance is 0.01."
    )
    with pytest.raises(CalculationError, match=f"^{re.escape(message)}$"):
        check_final_balance(final_balance=Decimal("0.01"), expected_final_balance=ZERO_AMOUNT)
