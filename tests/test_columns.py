"""Tests for ``to_columns``: the columns' names, order, types, scales and contents.

The same columns read into Polars are tested in ``tests/test_dataframes.py``.
"""

import dataclasses
from datetime import date
from decimal import Decimal
from typing import cast

from loanschedule import Repayment, Schedule

KIND_TYPES = {"text": str, "count": int, "date": date, "money": Decimal, "rate": Decimal}
"""The Python type of each kind of column, as ``expected_columns`` in ``conftest.py`` names them."""

KIND_EXPONENTS = {"money": -2, "rate": -10}
"""The decimal exponent of every value in a ``Decimal`` column: 2 places for money, 10 for rates."""


def test_to_columns_follows_the_documented_schema(
    mortgage_columns: dict[str, list[object]], expected_columns: dict[str, str]
) -> None:
    """The columns are exactly the documented 15, in order, each one value per repayment.

    Why: The column names and order are a contract: users' DataFrame code and the planned
    exports rely on them, so any change must be deliberate.
    """
    assert list(mortgage_columns) == list(expected_columns)
    assert {len(values) for values in mortgage_columns.values()} == {300}


def test_to_columns_gives_each_column_one_type_and_one_scale(
    mortgage_columns: dict[str, list[object]], expected_columns: dict[str, str]
) -> None:
    """Each column holds one Python type; money has 2 decimal places and the rate exactly 10.

    Why: DataFrame libraries read a column as one type with one fixed scale, so a stray 1 or
    3 decimal places, or a mixed type, would change the column's type or lose precision.
    """
    for name, kind in expected_columns.items():
        assert {type(value) for value in mortgage_columns[name]} == {KIND_TYPES[kind]}, name
        if kind in KIND_EXPONENTS:
            exponents = {
                cast(Decimal, value).as_tuple().exponent for value in mortgage_columns[name]
            }
            assert exponents == {KIND_EXPONENTS[kind]}, name


def test_to_columns_matches_the_repayments_and_repeats_the_loan(
    mortgage_schedule: Schedule, mortgage_columns: dict[str, list[object]]
) -> None:
    """Each repayment column equals that field of every repayment; loan columns repeat the loan.

    Why: The columns must be the same figures as the schedule, rearranged, and every row must
    say which loan it belongs to once several schedules share a table.
    """
    for repayment_field in dataclasses.fields(Repayment):
        assert mortgage_columns[repayment_field.name] == [
            getattr(repayment, repayment_field.name) for repayment in mortgage_schedule.repayments
        ]
    assert set(mortgage_columns["loan_id"]) == {"LOAN-001"}
    assert set(mortgage_columns["scenario_label"]) == {"rates +2%"}
    assert set(mortgage_columns["original_principal"]) == {Decimal("200_000.00")}
    assert set(mortgage_columns["currency"]) == {"GBP"}
