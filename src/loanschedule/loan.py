"""A loan's inputs, and what can be worked out from them before building a schedule.

``Loan`` is an immutable record, checked when it's created. The functions here describe a loan
without building its schedule. For what-ifs, use :func:`dataclasses.replace`, which checks the
changed copy the same way.
"""

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum

from loanschedule.internal.dates import repayment_dates
from loanschedule.internal.money import calculation_context
from loanschedule.internal.validators import (
    validate_arguments,
    validate_date,
    validate_number_of_repayments,
    validate_principal,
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
class Loan:
    """A loan's inputs, checked when the record is created.

    Every argument must be named, and the record is immutable. An invalid ``Loan`` can't exist,
    but a valid one can still be refused by :func:`~loanschedule.build_schedule` in a rare case
    (see its Raises section).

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
        >>> import dataclasses
        >>> loan = Loan(
        ...     original_principal=Decimal("200_000.00"),
        ...     annual_rate=Decimal("0.045"),
        ...     number_of_repayments=300,
        ...     start_date=date(2027, 1, 1),
        ... )
        >>> maturity_date(loan), term_years(loan)
        (datetime.date(2052, 1, 1), Decimal('25'))
        >>> what_if = dataclasses.replace(loan, annual_rate=Decimal("0.065"))
        >>> what_if.annual_rate, loan.annual_rate
        (Decimal('0.065'), Decimal('0.045'))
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
        validate_principal(value=self.original_principal, name="original_principal")
        validate_rate(value=self.annual_rate, name="annual_rate")
        validate_number_of_repayments(value=self.number_of_repayments, name="number_of_repayments")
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


@validate_arguments
def due_dates(loan: Loan) -> tuple[date, ...]:
    """Return the due date of every repayment, in order.

    Due dates keep the start date's day of the month. When a month is shorter, the repayment
    falls due on its last day, and returns to the original day afterwards.

    Raises:
        InvalidInputError: If ``loan`` isn't a :class:`Loan`.

    Example:
        >>> due_dates(Loan(
        ...     original_principal=Decimal("1_000.00"), annual_rate=Decimal("0.05"),
        ...     number_of_repayments=3, start_date=date(2027, 12, 31),
        ... ))
        (datetime.date(2028, 1, 31), datetime.date(2028, 2, 29), datetime.date(2028, 3, 31))
    """
    return repayment_dates(
        start_date=loan.start_date,
        number_of_repayments=loan.number_of_repayments,
        repayments_per_year=loan.repayment_frequency.per_year,
    )


@validate_arguments
def maturity_date(loan: Loan) -> date:
    """Return the due date of the last repayment.

    Raises:
        InvalidInputError: If ``loan`` isn't a :class:`Loan`.
    """
    return due_dates(loan)[-1]


@validate_arguments
def term_years(loan: Loan) -> Decimal:
    """Return the loan's term in years: number of repayments / repayments per year.

    Not rounded, so a term that isn't a whole number of years has many decimal places, e.g.
    301 monthly repayments is ``Decimal('25.08333333333333333333333333')``.

    Raises:
        InvalidInputError: If ``loan`` isn't a :class:`Loan`.
    """
    with calculation_context():
        return Decimal(loan.number_of_repayments) / loan.repayment_frequency.per_year
