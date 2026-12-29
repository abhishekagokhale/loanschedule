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
import pytest

from loanschedule import Loan, Repayment, build_schedule, due_dates, total_interest, total_repaid
from loanschedule.internal.calculation import calculate_annuity_schedule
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


def changing_rate_schedule_as_text(
    loan: Loan, annual_rates: tuple[Decimal, ...]
) -> list[dict[str, str]]:
    """Return the loan's schedule at the given rate per repayment, as text per repayment.

    ``Loan`` takes a single rate, so this calls the internal calculation with one rate per
    repayment, the same way ``build_schedule`` calls it with the loan's rate repeated.
    """
    repayments = calculate_annuity_schedule(
        original_principal=loan.original_principal,
        annual_rates=annual_rates,
        start_date=loan.start_date,
        due_dates=due_dates(loan),
        repayments_per_year=loan.repayment_frequency.per_year,
        row_factory=Repayment,
        rounding=loan.rounding_mode,
    )
    return [
        {name: str(value) for name, value in dataclasses.asdict(repayment).items()}
        for repayment in repayments
    ]


CHANGING_RATE_KNOWN_ANSWERS = {
    "annuity_fix_then_reversion": (
        {},
        (Decimal("0.045"),) * 24 + (Decimal("0.0699"),) * 276,
    ),
    "loan_stepped_rate_20k_60m": (
        {"original_principal": Decimal("20_000.00"), "number_of_repayments": 60},
        (Decimal("0.06"),) * 24 + (Decimal("0.08"),) * 24 + (Decimal("0.06"),) * 12,
    ),
}
"""Known answers whose rate changes: the file name, the loan's inputs that differ from the
mortgage fixture, and the rate for each repayment.

- ``annuity_fix_then_reversion``: £200,000 over 300 months, 4.5% for 24 repayments then
  6.99%. One switch, upwards.
- ``loan_stepped_rate_20k_60m``: a £20,000 personal loan over 60 months, 6% for 24
  repayments, 8% for 24, then back to 6%. Two switches, one up and one down, returning to the
  starting rate.
"""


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


@pytest.mark.parametrize("name", CHANGING_RATE_KNOWN_ANSWERS)
def test_rate_change_schedule_output_csv(mortgage_with: Callable[..., Loan], name: str) -> None:
    """A loan whose rate changes matches its known-answer CSV in every field, to the penny.

    Scenarios: see ``CHANGING_RATE_KNOWN_ANSWERS``. The repayment is recalculated at each rate
    change, on the balance then, over the repayments left.
    Source: ``tests/data/known_answers/<name>.csv``.

    Why: A switch is where the balance, the repayments left and the rounding all meet, so a
    mistake in recalculating shows there first. The second scenario's fall back to the
    starting rate catches a calculation that compares each rate with the first one instead of
    the previous one. Compared with an independent source.
    """
    inputs, annual_rates = CHANGING_RATE_KNOWN_ANSWERS[name]
    expected = read_known_answer_csv(KNOWN_ANSWERS / f"{name}.csv")
    assert changing_rate_schedule_as_text(mortgage_with(**inputs), annual_rates) == expected


@pytest.mark.parametrize("name", CHANGING_RATE_KNOWN_ANSWERS)
def test_rate_change_schedule_output_xlsx(mortgage_with: Callable[..., Loan], name: str) -> None:
    """A loan whose rate changes matches the values in its known-answer workbook.

    Source: ``tests/data/known_answers/<name>.xlsx``, built with PMT, EDATE and ROUND formulas
    (PMT again on the balance where the rate changes) and recalculated in a spreadsheet.

    Why: Each CSV is exported from its workbook, so checking both proves the export didn't
    change any figure.
    """
    inputs, annual_rates = CHANGING_RATE_KNOWN_ANSWERS[name]
    loan = mortgage_with(**inputs)
    expected = read_known_answer_workbook(
        KNOWN_ANSWERS / f"{name}.xlsx", number_of_repayments=loan.number_of_repayments
    )
    assert changing_rate_schedule_as_text(loan, annual_rates) == expected
