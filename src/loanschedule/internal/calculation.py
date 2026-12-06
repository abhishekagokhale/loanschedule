"""The calculation behind ``ScheduleBuilder.build_schedule()``: a fixed-rate annuity loan.

Each repayment period runs the same steps:

1. Interest for the period: opening balance * yearly rate / repayments per year, rounded to
   the penny.
2. Repayment: the level repayment, solved once at the start and rounded to the penny. The
   last repayment is the opening balance plus interest instead, so the loan closes exactly.
3. Split: principal repaid = repayment - interest.
4. Check the row balances, and at the end check the final closing balance.

The results are returned as columns (one tuple per field) rather than as row objects.

Internal module: see ``docs/guides/building-a-schedule.md`` for the user-facing rules.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from loanschedule.exceptions import CalculationError, InvalidInputError
from loanschedule.internal.dates import add_months
from loanschedule.internal.money import (
    DEFAULT_ROUNDING,
    RATE_PLACES,
    calculation_context,
    round_money,
)

ZERO: Decimal = Decimal("0.00")


@dataclass(frozen=True, kw_only=True, slots=True)
class ScheduleColumns:
    """A calculated schedule stored as columns: one tuple per field, one entry per repayment.

    Field names match ``ScheduledRepayment``. Money has exactly 2 decimal places and rates
    exactly :data:`~loanschedule.internal.money.RATE_PLACES`.
    """

    repayment_number: tuple[int, ...]
    accrual_start: tuple[date, ...]
    due_date: tuple[date, ...]
    accrual_days: tuple[int, ...]
    opening_balance: tuple[Decimal, ...]
    annual_rate: tuple[Decimal, ...]
    amount: tuple[Decimal, ...]
    interest_paid: tuple[Decimal, ...]
    interest_capitalised: tuple[Decimal, ...]
    principal_repaid: tuple[Decimal, ...]
    closing_balance: tuple[Decimal, ...]


def level_repayment(
    *,
    principal: Decimal,
    periodic_rate: Decimal,
    number_of_repayments: int,
    rounding: str = DEFAULT_ROUNDING,
) -> Decimal:
    """Return the equal repayment that clears ``principal`` over ``number_of_repayments``.

    The annuity formula, the same as Excel's ``PMT``, rounded to the penny:
    ``principal * r / (1 - (1 + r) ** -n)``, or ``principal / n`` when the rate is zero.

    Example:
        >>> level_repayment(principal=Decimal("200000.00"), periodic_rate=Decimal("0.00375"),
        ...                 number_of_repayments=300)
        Decimal('1111.66')
        >>> level_repayment(principal=Decimal("1200.00"), periodic_rate=Decimal("0"),
        ...                 number_of_repayments=12)
        Decimal('100.00')
    """
    with calculation_context():
        if periodic_rate == 0:
            exact = principal / number_of_repayments
        else:
            exact = principal * periodic_rate / (1 - (1 + periodic_rate) ** -number_of_repayments)
    return round_money(amount=exact, rounding=rounding)


def periodic_interest(
    *,
    balance: Decimal,
    annual_rate: Decimal,
    repayments_per_year: int,
    rounding: str = DEFAULT_ROUNDING,
) -> Decimal:
    """Return one period's interest: balance * yearly rate / repayments per year, to the penny.

    Example:
        >>> periodic_interest(balance=Decimal("200000.00"), annual_rate=Decimal("0.045"),
        ...                   repayments_per_year=12)
        Decimal('750.00')
    """
    with calculation_context():
        exact = balance * annual_rate / repayments_per_year
    return round_money(amount=exact, rounding=rounding)


def check_row_balances(
    *,
    repayment_number: int,
    opening_balance: Decimal,
    amount: Decimal,
    interest_paid: Decimal,
    interest_capitalised: Decimal,
    principal_repaid: Decimal,
    closing_balance: Decimal,
) -> None:
    """Check that one row's figures add up.

    The repayment must equal interest paid plus principal repaid, and the closing balance must
    equal the opening balance plus capitalised interest minus principal repaid.

    Raises:
        CalculationError: If either doesn't hold. This signals a bug in the library.

    Example:
        >>> check_row_balances(repayment_number=1, opening_balance=Decimal("200000.00"),
        ...                    amount=Decimal("1111.66"), interest_paid=Decimal("750.00"),
        ...                    interest_capitalised=ZERO, principal_repaid=Decimal("361.66"),
        ...                    closing_balance=Decimal("199638.34"))
    """
    with calculation_context():
        expected_amount = interest_paid + principal_repaid
        expected_closing = opening_balance + interest_capitalised - principal_repaid
    if amount != expected_amount:
        raise CalculationError(
            f"Repayment {repayment_number} doesn't add up: expected a repayment of "
            f"{expected_amount} (interest plus principal), but calculated {amount}."
        )
    if closing_balance != expected_closing:
        raise CalculationError(
            f"Repayment {repayment_number} doesn't balance: expected a closing balance of "
            f"{expected_closing}, but calculated {closing_balance}."
        )


def check_final_balance(*, final_balance: Decimal, expected_final_balance: Decimal) -> None:
    """Check that the schedule ends at the balance the loan type expects.

    For a fully repaid loan that is ``0.00``. The expected value is an input, so loans that end
    with a balance outstanding can use the same check.

    Raises:
        CalculationError: If the balances differ. This signals a bug in the library.

    Example:
        >>> check_final_balance(final_balance=ZERO, expected_final_balance=ZERO)
    """
    if final_balance != expected_final_balance:
        raise CalculationError(
            f"The schedule doesn't end at the expected balance: expected {expected_final_balance}, "
            f"but the last closing balance is {final_balance}."
        )


def calculate_annuity_schedule(
    *,
    original_principal: Decimal,
    annual_rate: Decimal,
    number_of_repayments: int,
    start_date: date,
    repayments_per_year: int,
    rounding: str = DEFAULT_ROUNDING,
) -> ScheduleColumns:
    """Calculate a fixed-rate annuity schedule from already-validated inputs.

    ``original_principal`` is rounded to the penny first. The first repayment falls due one
    repayment period after ``start_date``.

    Raises:
        InvalidInputError: If rounding the level repayment to the penny would repay the loan
            before the last repayment. Rounding up overpays by up to half a penny a month, and
            interest compounds that, so this can happen for small loans at high rates over
            long terms.
        CalculationError: If a row or the final balance doesn't add up (a library bug).

    Example:
        >>> columns = calculate_annuity_schedule(
        ...     original_principal=Decimal("1200.00"), annual_rate=Decimal("0"),
        ...     number_of_repayments=12, start_date=date(2027, 1, 1), repayments_per_year=12)
        >>> columns.amount[0], columns.due_date[-1], columns.closing_balance[-1]
        (Decimal('100.00'), datetime.date(2028, 1, 1), Decimal('0.00'))
    """
    months_per_repayment = 12 // repayments_per_year
    principal = round_money(amount=original_principal, rounding=rounding)
    with calculation_context():
        rate = annual_rate.quantize(Decimal(1).scaleb(-RATE_PLACES))
        periodic_rate = annual_rate / repayments_per_year
    repayment = level_repayment(
        principal=principal,
        periodic_rate=periodic_rate,
        number_of_repayments=number_of_repayments,
        rounding=rounding,
    )
    numbers: list[int] = []
    accrual_starts: list[date] = []
    due_dates: list[date] = []
    amounts: list[Decimal] = []
    interests: list[Decimal] = []
    principals_repaid: list[Decimal] = []
    openings: list[Decimal] = []
    closings: list[Decimal] = []
    balance = principal
    accrual_start = start_date
    for number in range(1, number_of_repayments + 1):
        due_date = add_months(start=start_date, months=number * months_per_repayment)
        interest = periodic_interest(
            balance=balance,
            annual_rate=annual_rate,
            repayments_per_year=repayments_per_year,
            rounding=rounding,
        )
        with calculation_context():
            amount = balance + interest if number == number_of_repayments else repayment
            principal_repaid = amount - interest
            closing = balance - principal_repaid
        if closing < 0:
            raise InvalidInputError(
                f"original_principal {original_principal!r} can't be repaid in "
                f"{number_of_repayments} equal repayments rounded to the penny: the repayment of "
                f"{repayment} overpays the loan at repayment {number}, before the last one. "
                "Use fewer repayments or a larger original_principal."
            )
        check_row_balances(
            repayment_number=number,
            opening_balance=balance,
            amount=amount,
            interest_paid=interest,
            interest_capitalised=ZERO,
            principal_repaid=principal_repaid,
            closing_balance=closing,
        )
        numbers.append(number)
        accrual_starts.append(accrual_start)
        due_dates.append(due_date)
        openings.append(balance)
        amounts.append(amount)
        interests.append(interest)
        principals_repaid.append(principal_repaid)
        closings.append(closing)
        balance, accrual_start = closing, due_date
    check_final_balance(final_balance=balance, expected_final_balance=ZERO)
    return ScheduleColumns(
        repayment_number=tuple(numbers),
        accrual_start=tuple(accrual_starts),
        due_date=tuple(due_dates),
        accrual_days=tuple(
            (due - begin).days for begin, due in zip(accrual_starts, due_dates, strict=True)
        ),
        opening_balance=tuple(openings),
        annual_rate=(rate,) * number_of_repayments,
        amount=tuple(amounts),
        interest_paid=tuple(interests),
        interest_capitalised=(ZERO,) * number_of_repayments,
        principal_repaid=tuple(principals_repaid),
        closing_balance=tuple(closings),
    )
