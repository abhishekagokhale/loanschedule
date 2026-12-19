"""Tests that a schedule's columns become a DataFrame with the documented column types.

Polars is a development dependency only: loanschedule itself doesn't depend on it.
"""

from collections.abc import Callable

import polars as pl

from loanschedule import Loan, build_schedule, to_columns, total_repaid

MakeMortgage = Callable[..., Loan]
"""The type of the ``mortgage_with`` fixture from ``conftest.py``."""


def test_polars_reads_the_columns_with_the_documented_types(mortgage_with: MakeMortgage) -> None:
    """``pl.DataFrame(to_columns(schedule))`` gives text, whole numbers, dates and fixed decimals.

    Money columns become ``Decimal`` with 2 decimal places and the rate ``Decimal`` with 10, so
    no figure is rounded or turned into a float on the way in: adding up the amounts in Polars
    gives exactly the library's total.

    Why: Turning a schedule into a DataFrame is the main way analysts will use it. Polars reads
    the types from the values, so this proves the values give it exact types to read.
    """
    schedule = build_schedule(mortgage_with(loan_id="LOAN-001"))
    frame = pl.DataFrame(to_columns(schedule))
    decimal_scales = {
        name: dtype.scale for name, dtype in frame.schema.items() if isinstance(dtype, pl.Decimal)
    }
    other_types = {
        name: dtype for name, dtype in frame.schema.items() if not isinstance(dtype, pl.Decimal)
    }
    assert decimal_scales == {
        "opening_balance": 2,
        "annual_rate": 10,
        "amount": 2,
        "interest_paid": 2,
        "interest_capitalised": 2,
        "principal_repaid": 2,
        "closing_balance": 2,
        "original_principal": 2,
    }
    assert other_types == {
        "loan_id": pl.String,
        "scenario_label": pl.String,
        "repayment_number": pl.Int64,
        "accrual_start": pl.Date,
        "due_date": pl.Date,
        "accrual_days": pl.Int64,
        "currency": pl.String,
    }
    assert frame.height == 300
    assert frame["amount"].sum() == total_repaid(schedule)
