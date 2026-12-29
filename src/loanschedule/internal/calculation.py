"""The calculation behind ``build_schedule()``: an annuity loan whose rate can change.

Each repayment has its own yearly rate. Each repayment period runs the same steps:

1. If the rate differs from the previous repayment's (or this is the first repayment), solve
   the equal repayment for the current balance, the rate and the repayments left. Otherwise
   keep the equal repayment from before, so repayments stay level within each rate.
2. Interest for the period: opening balance * yearly rate / repayments per year, rounded to
   the penny.
3. Repayment: the equal repayment. The last repayment is the opening balance plus interest
   instead, so the loan closes exactly.
4. Split: principal repaid = repayment - interest.
5. Refuse the loan if rounding has overpaid it before the last repayment.
6. Check the row adds up. After the last row, check the final closing balance.

With the same rate for every repayment, step 1 solves the equal repayment once, at the start.

The calculation works out each row's values, but doesn't decide what a row is. Internal code
can't import the public ``Repayment`` class (``schedule.py`` imports this module, so importing
back would be circular), so the caller passes in a :class:`RowFactory` that builds each row
from its values: ``build_schedule`` passes ``Repayment``, and tests pass ``dict``.

Internal module: see ``docs/guides/building-a-schedule.md`` for the user-facing rules.
"""

from datetime import date
from decimal import Decimal
from typing import Protocol, TypeVar

from loanschedule.exceptions import CalculationError, InvalidInputError
from loanschedule.internal.money import (
    DEFAULT_ROUNDING,
    RATE_DECIMAL_PLACES,
    ZERO_AMOUNT,
    calculation_context,
    round_money,
)

Row = TypeVar("Row")
Row_co = TypeVar("Row_co", covariant=True)


class RowFactory(Protocol[Row_co]):
    """Builds one schedule row from its values, all given as keyword arguments.

    The arguments are named and typed like the fields of the public ``Repayment``, so mypy
    checks that ``Repayment`` fits: a field renamed, added or retyped on one side but not the
    other fails type checking. ``dict`` fits too, giving plain dictionaries.
    """

    def __call__(
        self,
        *,
        repayment_number: int,
        accrual_start: date,
        due_date: date,
        accrual_days: int,
        opening_balance: Decimal,
        annual_rate: Decimal,
        amount: Decimal,
        interest_paid: Decimal,
        interest_capitalised: Decimal,
        principal_repaid: Decimal,
        closing_balance: Decimal,
    ) -> Row_co:
        """Return the row for one repayment."""
        ...


def equal_repayment(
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
        >>> equal_repayment(principal=Decimal("200_000.00"), periodic_rate=Decimal("0.00375"),
        ...                 number_of_repayments=300)
        Decimal('1111.66')
        >>> equal_repayment(principal=Decimal("1_200.00"), periodic_rate=Decimal("0"),
        ...                 number_of_repayments=12)
        Decimal('100.00')
    """
    with calculation_context():
        if periodic_rate == 0:
            unrounded_repayment = principal / number_of_repayments
        else:
            unrounded_repayment = (
                principal * periodic_rate / (1 - (1 + periodic_rate) ** -number_of_repayments)
            )
    return round_money(amount=unrounded_repayment, rounding=rounding)


def periodic_interest(
    *,
    balance: Decimal,
    annual_rate: Decimal,
    repayments_per_year: int,
    rounding: str = DEFAULT_ROUNDING,
) -> Decimal:
    """Return one period's interest: balance * yearly rate / repayments per year, to the penny.

    Example:
        >>> periodic_interest(balance=Decimal("200_000.00"), annual_rate=Decimal("0.045"),
        ...                   repayments_per_year=12)
        Decimal('750.00')
    """
    with calculation_context():
        unrounded_interest = balance * annual_rate / repayments_per_year
    return round_money(amount=unrounded_interest, rounding=rounding)


def check_repayment_adds_up(
    *,
    repayment_number: int,
    opening_balance: Decimal,
    amount: Decimal,
    interest_paid: Decimal,
    interest_capitalised: Decimal,
    principal_repaid: Decimal,
    closing_balance: Decimal,
) -> None:
    """Check that one repayment's figures add up.

    The repayment must equal interest paid plus principal repaid, and the closing balance must
    equal the opening balance plus capitalised interest minus principal repaid.

    Raises:
        CalculationError: If either doesn't hold. This signals a bug in the library.

    Example:
        >>> check_repayment_adds_up(repayment_number=1, opening_balance=Decimal("200_000.00"),
        ...                    amount=Decimal("1_111.66"), interest_paid=Decimal("750.00"),
        ...                    interest_capitalised=ZERO_AMOUNT, principal_repaid=Decimal("361.66"),
        ...                    closing_balance=Decimal("199_638.34"))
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
        >>> check_final_balance(final_balance=ZERO_AMOUNT, expected_final_balance=ZERO_AMOUNT)
    """
    if final_balance != expected_final_balance:
        raise CalculationError(
            f"The schedule doesn't end at the expected balance: expected {expected_final_balance}, "
            f"but the last closing balance is {final_balance}."
        )


def calculate_annuity_schedule(
    *,
    original_principal: Decimal,
    annual_rates: tuple[Decimal, ...],
    start_date: date,
    due_dates: tuple[date, ...],
    repayments_per_year: int,
    row_factory: RowFactory[Row],
    rounding: str = DEFAULT_ROUNDING,
) -> tuple[Row, ...]:
    """Calculate an annuity schedule, with a yearly rate per repayment, from validated inputs.

    ``original_principal`` is rounded to the penny first. There is one repayment per due date.
    The equal repayment is recalculated only where the rate changes, never at other times: see
    decision record 11.

    Args:
        original_principal: The amount borrowed.
        annual_rates: The yearly rate, as a fraction, for each repayment in order. Must have
            one rate per due date. Rates are compared by value, so ``Decimal("0.045")`` then
            ``Decimal("0.0450")`` isn't a change.
        start_date: When interest starts accruing for the first repayment.
        due_dates: The due date of every repayment, in order.
        repayments_per_year: Used to turn a yearly rate into a periodic one.
        row_factory: Builds each row the schedule returns. Called once per repayment, in order,
            with that repayment's values as keyword arguments (see :class:`RowFactory`).
            ``build_schedule`` passes ``Repayment``; tests pass ``dict``. It's passed in
            because this internal module can't import the public ``Repayment`` class.
        rounding: The :mod:`decimal` rounding mode for money.

    Raises:
        InvalidInputError: If rounding an equal repayment to the penny would repay the loan
            before the last repayment. Rounding up overpays by up to half a penny a month, and
            interest compounds that, so this can happen for small loans at high rates over
            long terms.
        CalculationError: If ``annual_rates`` and ``due_dates`` differ in length, or a row or
            the final balance doesn't add up (library bugs).

    Example:
        >>> rows = calculate_annuity_schedule(
        ...     original_principal=Decimal("1_200.00"),
        ...     annual_rates=(Decimal("0.12"), Decimal("0.24")),
        ...     start_date=date(2027, 1, 1), due_dates=(date(2027, 2, 1), date(2027, 3, 1)),
        ...     repayments_per_year=12, row_factory=dict)
        >>> [(row["annual_rate"], row["amount"], row["closing_balance"]) for row in rows]
        [(Decimal('0.1200000000'), Decimal('609.01'), Decimal('602.99')), (Decimal('0.2400000000'), Decimal('615.05'), Decimal('0.00'))]
    """  # noqa: E501
    number_of_repayments = len(due_dates)
    if len(annual_rates) != number_of_repayments:
        raise CalculationError(
            f"Expected one annual rate per repayment ({number_of_repayments}), but received "
            f"{len(annual_rates)}. This is a bug in loanschedule: please report it."
        )
    principal = round_money(amount=original_principal, rounding=rounding)
    rows: list[Row] = []
    balance, accrual_start = principal, start_date
    previous_rate: Decimal | None = None
    repayment, repayment_set_at = ZERO_AMOUNT, 0
    for number, (due_date, annual_rate) in enumerate(
        zip(due_dates, annual_rates, strict=True), start=1
    ):
        if annual_rate != previous_rate:
            with calculation_context():
                periodic_rate = annual_rate / repayments_per_year
            repayment = equal_repayment(
                principal=balance,
                periodic_rate=periodic_rate,
                number_of_repayments=number_of_repayments - number + 1,
                rounding=rounding,
            )
            previous_rate, repayment_set_at = annual_rate, number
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
            # Same value, shown with exactly RATE_DECIMAL_PLACES places in every row.
            rate_in_row = annual_rate.quantize(Decimal(1).scaleb(-RATE_DECIMAL_PLACES))
        if closing < 0:
            raise InvalidInputError(
                f"A loan of {principal} can't be repaid in {number_of_repayments} equal "
                f"repayments rounded to the penny: the repayment of {repayment}, set at "
                f"repayment {repayment_set_at} for an annual rate of {annual_rate}, overpays "
                f"it at repayment {number}, before the last one. "
                "Use fewer repayments or a larger original_principal."
            )
        check_repayment_adds_up(
            repayment_number=number,
            opening_balance=balance,
            amount=amount,
            interest_paid=interest,
            interest_capitalised=ZERO_AMOUNT,
            principal_repaid=principal_repaid,
            closing_balance=closing,
        )
        rows.append(
            row_factory(
                repayment_number=number,
                accrual_start=accrual_start,
                due_date=due_date,
                accrual_days=(due_date - accrual_start).days,
                opening_balance=balance,
                annual_rate=rate_in_row,
                amount=amount,
                interest_paid=interest,
                interest_capitalised=ZERO_AMOUNT,
                principal_repaid=principal_repaid,
                closing_balance=closing,
            )
        )
        balance, accrual_start = closing, due_date
    check_final_balance(final_balance=balance, expected_final_balance=ZERO_AMOUNT)
    return tuple(rows)
