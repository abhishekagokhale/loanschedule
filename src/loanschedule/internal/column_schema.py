"""The schema of :func:`~loanschedule.to_columns`: each column's name, order and kind.

Every column name is defined here once. :func:`~loanschedule.to_columns` builds its output
from :data:`COLUMNS`, so the order here is the order users see.

Internal module: the user-facing column list is in ``docs/guides/building-a-schedule.md``,
and the reasoning is in decision record 10.
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Final


class ColumnKind(StrEnum):
    """What a column holds, which fixes its Python type and, for decimals, its scale."""

    TEXT = "text"
    """Text, or ``None`` where the loan leaves it out (``loan_id``)."""
    COUNT = "count"
    """A whole number (``int``)."""
    DATE = "date"
    """A calendar date (:class:`datetime.date`)."""
    MONEY = "money"
    """A ``Decimal`` amount of money with exactly 2 decimal places."""
    RATE = "rate"
    """A ``Decimal`` annual interest rate with exactly 10 decimal places."""


@dataclass(frozen=True, kw_only=True, slots=True)
class Column:
    """One column: its name and what it holds."""

    name: str
    kind: ColumnKind


LOAN_ID: Final = Column(name="loan_id", kind=ColumnKind.TEXT)
"""The loan's ``loan_id``, repeated on every row."""

SCENARIO_LABEL: Final = Column(name="scenario_label", kind=ColumnKind.TEXT)
"""The loan's ``scenario_label``, repeated on every row."""

REPAYMENT_COLUMNS: Final = (
    Column(name="repayment_number", kind=ColumnKind.COUNT),
    Column(name="accrual_start", kind=ColumnKind.DATE),
    Column(name="due_date", kind=ColumnKind.DATE),
    Column(name="accrual_days", kind=ColumnKind.COUNT),
    Column(name="opening_balance", kind=ColumnKind.MONEY),
    Column(name="annual_rate", kind=ColumnKind.RATE),
    Column(name="amount", kind=ColumnKind.MONEY),
    Column(name="interest_paid", kind=ColumnKind.MONEY),
    Column(name="interest_capitalised", kind=ColumnKind.MONEY),
    Column(name="principal_repaid", kind=ColumnKind.MONEY),
    Column(name="closing_balance", kind=ColumnKind.MONEY),
)
"""One column per :class:`~loanschedule.Repayment` field, named after it and in field order."""

ORIGINAL_PRINCIPAL: Final = Column(name="original_principal", kind=ColumnKind.MONEY)
"""The loan's ``original_principal``, rounded to the penny, repeated on every row."""

CURRENCY_CODE: Final = Column(name="currency", kind=ColumnKind.TEXT)
"""The currency of every amount, repeated on every row."""

COLUMNS: Final = (LOAN_ID, SCENARIO_LABEL, *REPAYMENT_COLUMNS, ORIGINAL_PRINCIPAL, CURRENCY_CODE)
"""Every column, in the order :func:`~loanschedule.to_columns` returns them."""
