"""Tests that the column schema matches the documented columns and the ``Repayment`` fields."""

import dataclasses

from loanschedule import Repayment
from loanschedule.internal.column_schema import COLUMNS, REPAYMENT_COLUMNS


def test_the_column_list_is_the_documented_one(expected_columns: dict[str, str]) -> None:
    """``COLUMNS`` has the documented names, order and kinds, from the hand-written copy.

    Why: ``to_columns`` and its tests both follow ``COLUMNS``. Comparing it with a copy written
    out separately means a changed column fails here until the change is made on purpose.
    """
    assert [(column.name, column.kind.value) for column in COLUMNS] == list(
        expected_columns.items()
    )


def test_there_is_one_repayment_column_per_repayment_field() -> None:
    """``REPAYMENT_COLUMNS`` names every ``Repayment`` field, in field order, and nothing else.

    Why: ``to_columns`` reads each repayment column from the field of that name. A field added
    to ``Repayment`` without a column would be left out of every DataFrame.
    """
    assert [column.name for column in REPAYMENT_COLUMNS] == [
        repayment_field.name for repayment_field in dataclasses.fields(Repayment)
    ]
