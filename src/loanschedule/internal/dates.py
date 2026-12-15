"""Due dates: stepping a date forward by whole months, with the month-end rule.

Internal module: see ``docs/guides/building-a-schedule.md`` for the user-facing rule.
"""

import calendar
from datetime import date


def add_months(*, start: date, months: int) -> date:
    """Return the date ``months`` calendar months after ``start``, on the same day of the month.

    When that month is too short, the date moves back to the month's last day. The day is
    always taken from ``start``, so a loan starting on the 31st keeps falling due on the 31st
    in long months, rather than drifting to the 28th after February.

    Example:
        >>> add_months(start=date(2027, 1, 1), months=1)
        datetime.date(2027, 2, 1)
        >>> add_months(start=date(2027, 1, 31), months=1)
        datetime.date(2027, 2, 28)
        >>> add_months(start=date(2027, 1, 31), months=2)
        datetime.date(2027, 3, 31)
    """
    month_index = start.month - 1 + months
    year, month = start.year + month_index // 12, month_index % 12 + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(start.day, last_day))


def repayment_dates(
    *, start_date: date, number_of_repayments: int, repayments_per_year: int
) -> tuple[date, ...]:
    """Return the due date of every repayment: one repayment period apart, from ``start_date``.

    The single source of due dates, used both to describe a loan and to build its schedule.

    Example:
        >>> repayment_dates(start_date=date(2027, 1, 31), number_of_repayments=3,
        ...                 repayments_per_year=12)
        (datetime.date(2027, 2, 28), datetime.date(2027, 3, 31), datetime.date(2027, 4, 30))
    """
    months_per_repayment = 12 // repayments_per_year
    return tuple(
        add_months(start=start_date, months=number * months_per_repayment)
        for number in range(1, number_of_repayments + 1)
    )
