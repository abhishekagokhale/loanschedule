"""End-to-end tests: a whole schedule compared with an independently calculated known answer.

These are the library's main regression tests. The known answer was built in a spreadsheet with
formulas (PMT, EDATE and ROUND), not with this library's code. The workbook and its CSV export
are both in ``tests/data/known_answers/``, and each has its own test, so a difference shows which
copy disagrees.
"""

import csv
import dataclasses
import zipfile
from collections.abc import Callable
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree

from loanschedule import Loan, build_schedule, total_interest, total_repaid

KNOWN_ANSWERS = Path(__file__).parent / "data" / "known_answers"

SPREADSHEET_EPOCH = date(1899, 12, 30)
"""Day 0 of spreadsheet date numbers: Excel and LibreOffice store 1 January 2027 as 46388."""

COLUMN_FORMATS: dict[str, Callable[[str], str]] = {
    "repayment_number": lambda value: str(int(Decimal(value))),
    "accrual_start": lambda value: str(SPREADSHEET_EPOCH + timedelta(days=int(Decimal(value)))),
    "due_date": lambda value: str(SPREADSHEET_EPOCH + timedelta(days=int(Decimal(value)))),
    "accrual_days": lambda value: str(int(Decimal(value))),
    "annual_rate": lambda value: str(Decimal(value).quantize(Decimal("1E-10"))),
}
"""How to turn each workbook cell into the text the schedule prints. Every other column is money,
shown with 2 decimal places."""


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


def read_known_answer_workbook(path: Path) -> list[dict[str, str]]:
    """Return the schedule rows of a known-answer workbook, as text formatted like the schedule.

    Reads the values the spreadsheet calculated and stored when it was last recalculated, using
    only the standard library. The header row is the row whose first cell is
    ``repayment_number``; every row below it whose column A holds a whole number is a repayment.
    The totals and check rows under the schedule are skipped.
    """
    namespace = {"sheet": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(path) as workbook:
        sheet = ElementTree.fromstring(workbook.read("xl/worksheets/sheet1.xml"))
    rows = []
    for row in sheet.iterfind(".//sheet:sheetData/sheet:row", namespace):
        cells = {}
        for cell in row.iterfind("sheet:c", namespace):
            column = "".join(character for character in cell.get("r", "") if character.isalpha())
            text = cell.findtext("sheet:v", namespaces=namespace)
            if text is None:
                text = cell.findtext("sheet:is/sheet:t", namespaces=namespace)
            cells[column] = text
        rows.append([cells.get(column) for column in "ABCDEFGHIJK"])
    header_index = next(i for i, row in enumerate(rows) if row[0] == "repayment_number")
    header = [str(name) for name in rows[header_index]]
    repayments = [row for row in rows[header_index + 1 :] if (row[0] or "").isdigit()]
    return [
        {
            name: COLUMN_FORMATS.get(name, money_text)(str(value))
            for name, value in zip(header, row, strict=True)
        }
        for row in repayments
    ]


def money_text(value: str) -> str:
    """Return a spreadsheet number as money text with 2 decimal places: ``750`` → ``750.00``."""
    return str(Decimal(value).quantize(Decimal("0.01")))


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
    expected = read_known_answer_workbook(KNOWN_ANSWERS / "annuity_200k_4.5pct_300m.xlsx")
    assert schedule_as_text(mortgage_with()) == expected
