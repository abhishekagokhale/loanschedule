"""End-to-end tests: a whole schedule compared with an independently calculated known answer.

These are the library's main regression tests. The known answer was built in a spreadsheet with
formulas (PMT, EDATE and ROUND), not with this library's code. The workbook and its CSV export
are both in ``tests/data/known_answers/``, and each has its own test, so a difference shows which
copy disagrees.
"""

import csv
import dataclasses
from collections.abc import Callable
from decimal import Decimal
from pathlib import Path

import polars as pl

from loanschedule import Loan, build_schedule, total_interest, total_repaid
from loanschedule.internal.money import RATE_DECIMAL_PLACES

KNOWN_ANSWERS = Path(__file__).parent / "data" / "known_answers"

WORKBOOK_HEADER_ROW = 8
"""The header's position in the workbook, counting from 0: inputs and notes fill the rows above."""


def schedule_as_text(loan: Loan) -> list[dict[str, str]]:
    """Return the loan's schedule as one dict per repayment, with every value as text."""
    return [
        {name: str(value) for name, value in dataclasses.asdict(repayment).items()}
        for repayment in build_schedule(loan).repayments
    ]


def read_known_answer_csv(path: Path) -> list[dict[str, str]]:
    """Return the rows of a known-answer CSV, skipping its ``#`` comment lines."""
    with path.open(encoding="utf-8") as file:
        return list(csv.DictReader(line for line in file if not line.startswith("#")))


def read_known_answer_workbook(path: Path, *, number_of_repayments: int) -> list[dict[str, str]]:
    """Return a known-answer workbook's repayments, as text formatted like the schedule's.

    Polars reads the values the spreadsheet calculated. Spreadsheets store every number as a
    float, so whole numbers become ``int`` and amounts are written with the schedule's decimal
    places: 2 for money, 10 for the rate.
    """
    workbook = pl.read_excel(
        path,
        read_options={"header_row": WORKBOOK_HEADER_ROW, "n_rows": number_of_repayments},
    )
    whole_numbers, dates = ("repayment_number", "accrual_days"), ("accrual_start", "due_date")
    workbook = workbook.with_columns(
        pl.col(*whole_numbers).cast(pl.Int64),
        pl.col(*dates).cast(pl.Date),
        pl.exclude(*whole_numbers, *dates).cast(pl.Float64),
    )
    return [
        {
            name: f"{value:.{RATE_DECIMAL_PLACES if name == 'annual_rate' else 2}f}"
            if isinstance(value, float)
            else str(value)
            for name, value in row.items()
        }
        for row in workbook.iter_rows(named=True)
    ]


def test_end_to_end_loan_amortization_schedule_output_csv(
    mortgage_with: Callable[..., Loan],
) -> None:
    """Every field of all 300 repayments matches the known-answer CSV to the penny.

    Scenario: £200,000 at 4.5% over 300 monthly repayments from 1 January 2027.
    Source: ``tests/data/known_answers/annuity_200k_4.5pct_300m.csv``.

    Why: This is the library's core promise. Totals can match while individual repayments are
    wrong, so every field of every repayment is compared, and the totals as well.
    """
    expected = read_known_answer_csv(KNOWN_ANSWERS / "annuity_200k_4.5pct_300m.csv")
    loan = mortgage_with()
    assert schedule_as_text(loan) == expected
    schedule = build_schedule(loan)
    assert total_interest(schedule) == Decimal("133_500.69")
    assert total_repaid(schedule) == Decimal("333_500.69")


def test_end_to_end_loan_amortization_schedule_output_xlsx(
    mortgage_with: Callable[..., Loan],
) -> None:
    """Every field of all 300 repayments matches the values in the known-answer workbook.

    Scenario: the same loan as the CSV test. Source:
    ``tests/data/known_answers/annuity_200k_4.5pct_300m.xlsx``, built with PMT, EDATE and
    ROUND formulas and recalculated in a spreadsheet.

    Why: The CSV is exported from this workbook. Checking the workbook too proves the export
    didn't change any figure, so both committed copies of the known answer can be trusted.
    """
    loan = mortgage_with()
    expected = read_known_answer_workbook(
        KNOWN_ANSWERS / "annuity_200k_4.5pct_300m.xlsx",
        number_of_repayments=loan.number_of_repayments,
    )
    assert schedule_as_text(loan) == expected
