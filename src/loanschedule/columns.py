"""Lay a schedule out as columns, ready for a DataFrame.

:func:`to_columns` turns a :class:`~loanschedule.Schedule` into one list per column. The
column names, order and kinds are defined in ``internal/column_schema.py``.

See the "Columns for DataFrames" section of ``docs/guides/building-a-schedule.md``, and
decision record 10 for the reasoning.
"""

from loanschedule.internal.column_schema import (
    COLUMNS,
    CURRENCY_CODE,
    LOAN_ID,
    ORIGINAL_PRINCIPAL,
    SCENARIO_LABEL,
)
from loanschedule.internal.money import CURRENCY, round_money
from loanschedule.schedule import Schedule


def to_columns(schedule: Schedule) -> dict[str, list[object]]:
    """Return the schedule as columns: one list per column, one value per repayment.

    Pass the result straight to a DataFrame library, e.g. ``pl.DataFrame(to_columns(schedule))``
    or ``pd.DataFrame(to_columns(schedule))``. loanschedule itself doesn't depend on either.

    The columns, in this order:

    - ``loan_id`` and ``scenario_label``, from the loan, repeated on every row.
    - The eleven fields of :class:`~loanschedule.Repayment`, in their order, from
      ``repayment_number`` to ``closing_balance``.
    - ``original_principal`` (rounded to the penny, as the schedule uses it) and ``currency``,
      repeated on every row.

    Money has exactly 2 decimal places and ``annual_rate`` exactly 10, so each column has one
    fixed scale. Repeating the loan's details on every row lets schedules for several loans, or
    a loan and its what-ifs, be stacked in one table and still be told apart.

    Example:
        >>> from datetime import date
        >>> from decimal import Decimal
        >>> from loanschedule import Loan, build_schedule
        >>> columns = to_columns(build_schedule(Loan(
        ...     original_principal=Decimal("200_000.00"), annual_rate=Decimal("0.045"),
        ...     number_of_repayments=300, start_date=date(2027, 1, 1), loan_id="LOAN-001",
        ... )))
        >>> list(columns)[:4], len(columns)
        (['loan_id', 'scenario_label', 'repayment_number', 'accrual_start'], 15)
        >>> columns["amount"][:2], columns["loan_id"][0], columns["currency"][0]
        ([Decimal('1111.66'), Decimal('1111.66')], 'LOAN-001', 'GBP')
    """
    loan, repayments = schedule.loan, schedule.repayments
    from_loan: dict[str, object] = {
        LOAN_ID.name: loan.loan_id,
        SCENARIO_LABEL.name: loan.scenario_label,
        ORIGINAL_PRINCIPAL.name: round_money(
            amount=loan.original_principal, rounding=loan.rounding_mode
        ),
        CURRENCY_CODE.name: CURRENCY,
    }
    columns: dict[str, list[object]] = {}
    for column in COLUMNS:
        values: list[object]
        if column.name in from_loan:
            values = [from_loan[column.name]] * len(repayments)
        else:
            values = [getattr(repayment, column.name) for repayment in repayments]
        columns[column.name] = values
    return columns
