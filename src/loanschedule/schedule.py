"""Build a loan's repayment schedule.

``ScheduleBuilder`` holds a loan's inputs and is the one place schedules are built from.
``build_schedule()`` returns an ``AmortizationSchedule`` of ``ScheduledRepayment`` rows.

See ``docs/guides/building-a-schedule.md`` for a walk-through.
"""

import dataclasses
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum
from typing import Any

from loguru import logger

from loanschedule.internal.calculation import ScheduleColumns, calculate_annuity_schedule
from loanschedule.internal.dates import add_months
from loanschedule.internal.money import calculation_context
from loanschedule.internal.validators import (
    validate_date,
    validate_positive,
    validate_positive_int,
    validate_rate,
    validate_rounding_mode,
    validate_type,
)


class RepaymentFrequency(Enum):
    """How often repayments fall due.

    Example:
        >>> RepaymentFrequency.MONTHLY.per_year
        12
    """

    MONTHLY = 12

    @property
    def per_year(self) -> int:
        """The number of repayments in a year."""
        return int(self.value)


@dataclass(frozen=True, kw_only=True, slots=True)
class ScheduledRepayment:
    """One row of a schedule: a single repayment and the balances either side of it.

    Returned by :class:`AmortizationSchedule`; never created by users. Money has exactly
    2 decimal places and ``annual_rate`` exactly 10.

    Attributes:
        repayment_number: 1 for the first repayment, counting up.
        accrual_start: The date interest starts accruing for this repayment (the start date,
            then the previous due date).
        due_date: The date the repayment falls due.
        accrual_days: Days from ``accrual_start`` to ``due_date``.
        opening_balance: The balance before this repayment.
        annual_rate: The yearly interest rate applied, as a fraction (0.045 is 4.5%).
        amount: The repayment: interest paid plus principal repaid.
        interest_paid: The interest for the period, paid in this repayment.
        interest_capitalised: Interest added to the balance instead of paid (0.00 for an
            annuity loan).
        principal_repaid: The part of the repayment that reduces the balance.
        closing_balance: The balance after this repayment.

    Example:
        >>> from loanschedule import ScheduleBuilder
        >>> first = ScheduleBuilder(
        ...     original_principal=Decimal("200000.00"), annual_rate=Decimal("0.045"),
        ...     number_of_repayments=300, start_date=date(2027, 1, 1),
        ... ).build_schedule()[0]
        >>> first.amount, first.interest_paid, first.principal_repaid, first.closing_balance
        (Decimal('1111.66'), Decimal('750.00'), Decimal('361.66'), Decimal('199638.34'))
    """

    repayment_number: int
    accrual_start: date
    due_date: date
    accrual_days: int
    opening_balance: Decimal
    annual_rate: Decimal
    amount: Decimal
    interest_paid: Decimal
    interest_capitalised: Decimal
    principal_repaid: Decimal
    closing_balance: Decimal


@dataclass(frozen=True, kw_only=True, slots=True)
class ScheduleBuilder:
    """A loan's inputs, checked when created, ready to build its repayment schedule.

    Every argument must be named. Inputs are validated immediately, so an invalid builder can't
    exist. The builder is immutable: use :meth:`replace` for a changed copy.

    Attributes:
        original_principal: The amount borrowed, in pounds. Rounded to the penny.
        annual_rate: The fixed yearly interest rate, as a fraction (``Decimal("0.045")`` is
            4.5%), with at most 10 decimal places.
        number_of_repayments: How many repayments repay the loan (300 is 25 years, monthly).
        start_date: The date the loan starts. The first repayment falls due one month later.
        repayment_frequency: How often repayments fall due. Monthly.
        loan_id: An optional identifier, carried through to the schedule.
        scenario_label: A name for this set of inputs, e.g. ``"rates +2%"`` for a what-if.
        rounding_mode: The :mod:`decimal` rounding mode for money. Halves round up by default.

    Raises:
        InvalidInputError: If any input is invalid. The message names the argument, the value
            received and the fix.

    Example:
        >>> builder = ScheduleBuilder(
        ...     original_principal=Decimal("200000.00"),
        ...     annual_rate=Decimal("0.045"),
        ...     number_of_repayments=300,
        ...     start_date=date(2027, 1, 1),
        ... )
        >>> builder.maturity_date, builder.term_years
        (datetime.date(2052, 1, 1), Decimal('25'))
        >>> schedule = builder.build_schedule()
        >>> len(schedule), schedule.total_interest
        (300, Decimal('133500.69'))
    """

    original_principal: Decimal
    annual_rate: Decimal
    number_of_repayments: int
    start_date: date
    repayment_frequency: RepaymentFrequency = RepaymentFrequency.MONTHLY
    loan_id: str | None = None
    scenario_label: str = "contractual"
    rounding_mode: str = ROUND_HALF_UP

    def __post_init__(self) -> None:
        validate_positive(value=self.original_principal, name="original_principal")
        validate_rate(value=self.annual_rate, name="annual_rate")
        validate_positive_int(value=self.number_of_repayments, name="number_of_repayments")
        validate_date(value=self.start_date, name="start_date")
        validate_type(
            value=self.repayment_frequency,
            name="repayment_frequency",
            expected=RepaymentFrequency,
            description="a RepaymentFrequency",
            example="RepaymentFrequency.MONTHLY",
        )
        validate_type(
            value=self.loan_id,
            name="loan_id",
            expected=(str, type(None)),
            description="text (str) or None",
            example='"LOAN-001"',
        )
        validate_type(
            value=self.scenario_label,
            name="scenario_label",
            expected=str,
            description="text (str)",
            example='"contractual"',
        )
        validate_rounding_mode(value=self.rounding_mode, name="rounding_mode")

    @property
    def repayments_per_year(self) -> int:
        """The number of repayments in a year, from ``repayment_frequency``."""
        return self.repayment_frequency.per_year

    @property
    def due_dates(self) -> tuple[date, ...]:
        """The due date of every repayment, in order.

        Due dates keep the start date's day of the month. When a month is shorter, the
        repayment falls due on its last day, and returns to the original day afterwards.

        Example:
            >>> builder = ScheduleBuilder(
            ...     original_principal=Decimal("1000.00"), annual_rate=Decimal("0.05"),
            ...     number_of_repayments=3, start_date=date(2027, 12, 31),
            ... )
            >>> builder.due_dates
            (datetime.date(2028, 1, 31), datetime.date(2028, 2, 29), datetime.date(2028, 3, 31))
        """
        months = 12 // self.repayments_per_year
        return tuple(
            add_months(start=self.start_date, months=number * months)
            for number in range(1, self.number_of_repayments + 1)
        )

    @property
    def maturity_date(self) -> date:
        """The due date of the last repayment."""
        return self.due_dates[-1]

    @property
    def term_years(self) -> Decimal:
        """The loan's term in years: number of repayments ÷ repayments per year."""
        with calculation_context():
            return Decimal(self.number_of_repayments) / self.repayments_per_year

    def replace(self, **changes: Any) -> "ScheduleBuilder":
        """Return a copy with some inputs changed, validated like a new builder.

        Use it for what-if scenarios.

        Raises:
            InvalidInputError: If a changed input is invalid.
            TypeError: If a name isn't one of the builder's fields.

        Example:
            >>> base = ScheduleBuilder(
            ...     original_principal=Decimal("200000.00"), annual_rate=Decimal("0.045"),
            ...     number_of_repayments=300, start_date=date(2027, 1, 1),
            ... )
            >>> higher = base.replace(annual_rate=Decimal("0.065"), scenario_label="rates +2%")
            >>> higher.build_schedule()[0].amount
            Decimal('1350.41')
        """
        return dataclasses.replace(self, **changes)

    def build_schedule(self) -> "AmortizationSchedule":
        """Calculate the repayment schedule.

        Raises:
            InvalidInputError: If rounding the level repayment to the penny would repay the loan
                before the last repayment. This can happen for small loans at high rates over
                long terms.
        """
        logger.info("Building schedule for {}", self._describe_inputs())
        columns = calculate_annuity_schedule(
            original_principal=self.original_principal,
            annual_rate=self.annual_rate,
            number_of_repayments=self.number_of_repayments,
            start_date=self.start_date,
            repayments_per_year=self.repayments_per_year,
            rounding=self.rounding_mode,
        )
        return AmortizationSchedule(builder=self, _columns=columns)

    def _describe_inputs(self) -> str:
        """Return every input as ``name=value`` pairs, in field order, for log messages.

        Built from the dataclass fields, so new inputs appear in the log automatically.
        """
        pairs = []
        for item in dataclasses.fields(self):
            value = getattr(self, item.name)
            if isinstance(value, Enum):
                shown = value.name
            elif isinstance(value, str) or value is None:
                shown = repr(value)
            else:
                shown = str(value)
            pairs.append(f"{item.name}={shown}")
        return ", ".join(pairs)


@dataclass(frozen=True, kw_only=True, slots=True, repr=False)
class AmortizationSchedule:
    """A calculated repayment schedule: a sequence of :class:`ScheduledRepayment` rows.

    Returned by :meth:`ScheduleBuilder.build_schedule`; never created by users. Supports
    ``len()``, iteration and indexing (``schedule[0]``, ``schedule[-1]``). The data is stored as
    columns, and rows are created when you iterate or index.

    Attributes:
        builder: The builder that produced this schedule, for traceability and what-ifs.

    Example:
        >>> from loanschedule import ScheduleBuilder
        >>> schedule = ScheduleBuilder(
        ...     original_principal=Decimal("200000.00"), annual_rate=Decimal("0.045"),
        ...     number_of_repayments=300, start_date=date(2027, 1, 1),
        ... ).build_schedule()
        >>> schedule
        AmortizationSchedule(loan_id=None, scenario_label='contractual', repayments=300, total_repaid=Decimal('333500.69'), total_interest=Decimal('133500.69'))
        >>> schedule[-1].amount, schedule[-1].closing_balance
        (Decimal('1114.35'), Decimal('0.00'))
    """  # noqa: E501

    builder: ScheduleBuilder
    _columns: ScheduleColumns = field(repr=False)

    @property
    def repayments(self) -> tuple[ScheduledRepayment, ...]:
        """Every repayment, in order."""
        return tuple(self)

    @property
    def loan_id(self) -> str | None:
        """The builder's ``loan_id``."""
        return self.builder.loan_id

    @property
    def scenario_label(self) -> str:
        """The builder's ``scenario_label``."""
        return self.builder.scenario_label

    @property
    def total_interest(self) -> Decimal:
        """The sum of interest paid over the life of the loan."""
        with calculation_context():
            return sum(self._columns.interest_paid, start=Decimal("0.00"))

    @property
    def total_repaid(self) -> Decimal:
        """The sum of all repayments: principal plus interest."""
        with calculation_context():
            return sum(self._columns.amount, start=Decimal("0.00"))

    def __len__(self) -> int:
        return len(self._columns.repayment_number)

    def __getitem__(self, index: int) -> ScheduledRepayment:
        position = range(len(self))[index]
        columns = self._columns
        return ScheduledRepayment(
            repayment_number=columns.repayment_number[position],
            accrual_start=columns.accrual_start[position],
            due_date=columns.due_date[position],
            accrual_days=columns.accrual_days[position],
            opening_balance=columns.opening_balance[position],
            annual_rate=columns.annual_rate[position],
            amount=columns.amount[position],
            interest_paid=columns.interest_paid[position],
            interest_capitalised=columns.interest_capitalised[position],
            principal_repaid=columns.principal_repaid[position],
            closing_balance=columns.closing_balance[position],
        )

    def __iter__(self) -> Iterator[ScheduledRepayment]:
        return (self[position] for position in range(len(self)))

    def __repr__(self) -> str:
        return (
            f"AmortizationSchedule(loan_id={self.loan_id!r}, "
            f"scenario_label={self.scenario_label!r}, repayments={len(self)}, "
            f"total_repaid={self.total_repaid!r}, total_interest={self.total_interest!r})"
        )
