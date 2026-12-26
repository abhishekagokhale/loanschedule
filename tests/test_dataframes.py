"""Tests that a schedule's columns become a DataFrame with the documented column types.

Polars is a development dependency only: loanschedule itself doesn't depend on it.
"""

import polars as pl

from loanschedule import Schedule, total_repaid

KIND_DTYPES = {
    "text": pl.String,
    "count": pl.Int64,
    "date": pl.Date,
    "money": pl.Decimal(precision=38, scale=2),
    "rate": pl.Decimal(precision=38, scale=10),
}
"""The Polars type of each kind of column, as ``expected_columns`` in ``conftest.py`` names them."""


def test_polars_reads_the_columns_with_the_documented_types(
    mortgage_schedule: Schedule,
    mortgage_columns: dict[str, list[object]],
    expected_columns: dict[str, str],
) -> None:
    """``pl.DataFrame(to_columns(schedule))`` gives text, whole numbers, dates and fixed decimals.

    Money columns become ``Decimal`` with 2 decimal places and the rate ``Decimal`` with 10, so
    no figure is rounded or turned into a float on the way in: adding up the amounts in Polars
    gives exactly the library's total.

    Why: Turning a schedule into a DataFrame is the main way analysts will use it. Polars reads
    the types from the values, so this proves the values give it exact types to read.
    """
    frame = pl.DataFrame(mortgage_columns)
    assert dict(frame.schema) == {
        name: KIND_DTYPES[kind] for name, kind in expected_columns.items()
    }
    assert frame.height == 300
    assert frame["amount"].sum() == total_repaid(mortgage_schedule)
