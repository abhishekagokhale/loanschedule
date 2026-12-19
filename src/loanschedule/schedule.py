"""Build a loan's repayment schedule, and summarise it.

:func:`build_schedule` turns a :class:`~loanschedule.Loan` into a :class:`Schedule`: the loan
plus a tuple of :class:`Repayment` records. The totals are functions of a schedule, and
:func:`to_columns` lays a schedule out as columns, ready for a DataFrame.

Every function checks its argument's type with ``validate_arguments``.

See ``docs/guides/building-a-schedule.md`` for a walk-through.
"""

from dataclasses import dataclass, field, fields
from datetime import date
from decimal import Decimal

from loanschedule.internal.calculation import calculate_annuity_schedule
from loanschedule.internal.money import CURRENCY, ZERO_AMOUNT, calculation_context, round_money
from loanschedule.internal.validators import validate_arguments
from loanschedule.loan import Loan, due_dates


@dataclass(frozen=True, kw_only=True, slots=True)
class Repayment:
    """One repayment period of a schedule: the repayment, its interest and the balances.

    Created by :func:`build_schedule`. Money has exactly 2 decimal places and ``annual_rate``
    exactly 10.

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
        >>> loan = Loan(
        ...     original_principal=Decimal("200_000.00"), annual_rate=Decimal("0.045"),
        ...     number_of_repayments=300, start_date=date(2027, 1, 1),
        ... )
        >>> first = build_schedule(loan).repayments[0]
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
class Schedule:
    """A calculated repayment schedule: the loan it was built from, and one row per repayment.

    Created by :func:`build_schedule`. ``repayments`` is an ordinary tuple, so ``len()``, indexing,
    slicing and iteration all work. It's left out of the ``repr`` to keep it short.

    Attributes:
        loan: The loan this schedule was built from, for traceability and what-ifs.
        repayments: Every repayment, in order.

    Example:
        >>> schedule = build_schedule(Loan(
        ...     original_principal=Decimal("200_000.00"), annual_rate=Decimal("0.045"),
        ...     number_of_repayments=300, start_date=date(2027, 1, 1),
        ... ))
        >>> last = schedule.repayments[-1]
        >>> len(schedule.repayments), last.amount, last.closing_balance
        (300, Decimal('1114.35'), Decimal('0.00'))
    """

    loan: Loan
    repayments: tuple[Repayment, ...] = field(repr=False)


@validate_arguments
def build_schedule(loan: Loan) -> Schedule:
    """Calculate the repayment schedule for ``loan``.

    The same loan always gives an equal schedule.

    Raises:
        InvalidInputError: If ``loan`` isn't a :class:`~loanschedule.Loan`, or if rounding the
            equal repayment to the penny would repay the loan before the last repayment.
            Rounding up overpays by up to half a penny a month, and interest compounds that, so
            this can happen for small loans at high rates over long terms.

    Example:
        >>> schedule = build_schedule(Loan(
        ...     original_principal=Decimal("200_000.00"), annual_rate=Decimal("0.045"),
        ...     number_of_repayments=300, start_date=date(2027, 1, 1),
        ... ))
        >>> schedule.repayments[0].amount, total_interest(schedule)
        (Decimal('1111.66'), Decimal('133500.69'))
    """
    repayments = calculate_annuity_schedule(
        original_principal=loan.original_principal,
        annual_rate=loan.annual_rate,
        start_date=loan.start_date,
        due_dates=due_dates(loan),
        repayments_per_year=loan.repayment_frequency.per_year,
        make_row=Repayment,
        rounding=loan.rounding_mode,
    )
    return Schedule(loan=loan, repayments=repayments)


@validate_arguments
def total_interest(schedule: Schedule) -> Decimal:
    """Return the sum of interest paid over the life of the loan.

    Raises:
        InvalidInputError: If ``schedule`` isn't a :class:`Schedule`.
    """
    with calculation_context():
        return sum(
            (repayment.interest_paid for repayment in schedule.repayments), start=ZERO_AMOUNT
        )


@validate_arguments
def total_repaid(schedule: Schedule) -> Decimal:
    """Return the sum of all repayments: principal plus interest.

    Raises:
        InvalidInputError: If ``schedule`` isn't a :class:`Schedule`.
    """
    with calculation_context():
        return sum((repayment.amount for repayment in schedule.repayments), start=ZERO_AMOUNT)


@validate_arguments
def to_columns(schedule: Schedule) -> dict[str, list[object]]:
    """Return the schedule as columns: one list per column, one value per repayment.

    Pass the result straight to a DataFrame library, e.g. ``pl.DataFrame(to_columns(schedule))``
    or ``pd.DataFrame(to_columns(schedule))``. loanschedule itself doesn't depend on either.

    The columns, in this order:

    - ``loan_id`` and ``scenario_label``, from the loan, repeated on every row.
    - The eleven fields of :class:`Repayment`, in their order, from ``repayment_number`` to
      ``closing_balance``.
    - ``original_principal`` (rounded to the penny, as the schedule uses it) and ``currency``,
      repeated on every row.

    Money has exactly 2 decimal places and ``annual_rate`` exactly 10, so each column has one
    fixed scale. Repeating the loan's details on every row lets schedules for several loans, or
    a loan and its what-ifs, be stacked in one table and still be told apart.

    Raises:
        InvalidInputError: If ``schedule`` isn't a :class:`Schedule`.

    Example:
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
    per_repayment = len(repayments)
    original_principal = round_money(amount=loan.original_principal, rounding=loan.rounding_mode)
    columns: dict[str, list[object]] = {
        "loan_id": [loan.loan_id] * per_repayment,
        "scenario_label": [loan.scenario_label] * per_repayment,
    }
    for repayment_field in fields(Repayment):
        columns[repayment_field.name] = [
            getattr(repayment, repayment_field.name) for repayment in repayments
        ]
    columns["original_principal"] = [original_principal] * per_repayment
    columns["currency"] = [CURRENCY] * per_repayment
    return columns
