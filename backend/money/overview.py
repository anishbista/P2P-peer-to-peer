"""What the app shows about running and closed loans: to the borrower, and to each lender.

Only reads. Everything that moves money is in `services.py`.
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from core.clock import today
from loans.models import Instalment, Loan
from market.models import Pledge

from . import services
from .models import LenderShare, MoneyMove, Repayment
from .split import Holding, split

NOTHING = Decimal(0)
Status = MoneyMove.Status

# --- For the borrower ---

PAID, UNDER_WAY, LATE, OPEN, NOT_NEEDED = "PAID", "UNDER_WAY", "LATE", "OPEN", "NOT_NEEDED"


@dataclass(frozen=True)
class Line:
    """One line of the payment table."""

    instalment: Instalment
    state: str
    paid_on: date | None


@dataclass(frozen=True)
class LoanView:
    loan: Loan
    instalments: list[Line]
    # The instalment to pay now, or the one that comes. None: closed, or the table is not here yet.
    next: services.Next | None
    # Asked for, and not confirmed by the bank yet.
    under_way: Repayment | None
    # The last try did not work, and nothing was paid since.
    failed_before: bool
    # Confirmed by the bank, the newest first.
    payments: list[Repayment]
    paid: Decimal
    # When every instalment is paid on its day. Paying everything back early costs less.
    left: Decimal
    pays_off_from: date | None

    @property
    def can_pay_off(self) -> bool:
        return self.pays_off_from is not None and self.pays_off_from <= today()


def loans_of(user):
    """Of a borrower, the newest first."""
    return Loan.objects.filter(borrower=user).select_related("request")


def loan_view(loan: Loan) -> LoanView:
    repayments = list(
        loan.repayments.select_related("move", "instalment").order_by("-created_at", "-pk")
    )
    done = [item for item in repayments if item.move.status == Status.DONE]
    under_way = next((item for item in repayments if item.move.status == Status.ASKED), None)
    paid_on = {item.instalment_id: item.move.ended_on for item in done if item.instalment_id}
    lines, now, is_closed = [], today(), loan.status == Loan.Status.CLOSED
    for instalment in loan.instalments.order_by("number"):
        if instalment.pk in paid_on:
            state = PAID
        elif is_closed:
            state = NOT_NEEDED
        elif under_way and under_way.instalment_id in (instalment.pk, None):
            state = UNDER_WAY
        else:
            state = LATE if instalment.due_date < now else OPEN
        lines.append(Line(instalment, state, paid_on.get(instalment.pk)))
    return LoanView(
        loan=loan,
        instalments=lines,
        next=services.next_payment(loan),
        under_way=under_way,
        failed_before=bool(repayments) and repayments[0].move.status == Status.FAILED,
        payments=done,
        paid=sum((item.amount for item in done), NOTHING),
        left=sum(
            (line.instalment.amount for line in lines if line.state not in (PAID, NOT_NEEDED)),
            NOTHING,
        ),
        pays_off_from=services.pays_off_from(loan),
    )


# --- For a lender ---


@dataclass(frozen=True)
class Received:
    """One lender's part of one payment of the borrower."""

    paid_on: date
    principal: Decimal
    interest: Decimal
    # False: the borrower has paid, and our bank has not delivered it yet.
    has_arrived: bool

    @property
    def amount(self) -> Decimal:
        return self.principal + self.interest


@dataclass
class Totals:
    lent: Decimal = NOTHING
    # What is in the lender's bank account, and how much of it is interest.
    received: Decimal = NOTHING
    interest: Decimal = NOTHING
    # Expected when the borrower pays every instalment. Never a promise.
    to_come: Decimal = NOTHING
    # The part of `to_come` that should have been here already.
    late: Decimal = NOTHING
    # Written off, and not paid back since. Only money that was lent, never interest.
    lost: Decimal = NOTHING

    def add(self, other: "Totals"):
        for name in vars(self):
            setattr(self, name, getattr(self, name) + getattr(other, name))


@dataclass(frozen=True)
class Lent:
    """One loan as one of its lenders sees it."""

    pledge: Pledge
    loan: Loan
    totals: Totals
    received: list[Received]  # the newest first
    # The next instalment of the borrower, and this lender's part of it.
    next_date: date | None
    next_amount: Decimal | None


@dataclass
class Portfolio:
    totals: Totals = field(default_factory=Totals)
    loans: list[Lent] = field(default_factory=list)


def _expected(loan: Loan, share: LenderShare) -> list[tuple[date, Decimal]]:
    """(due date, part of this lender) of each instalment that is still to pay. Split with the
    same function as the real money, so both agree to the paisa."""
    shares, holdings = services.holdings_of(loan)
    index, expected = shares.index(share), []
    for instalment in services.unpaid_instalments(loan):
        parts = split(instalment.principal, instalment.interest, holdings)
        holdings = [
            Holding(had.share, had.principal + part.principal, had.interest + part.interest)
            for had, part in zip(holdings, parts, strict=True)
        ]
        expected.append((instalment.due_date, parts[index].amount))
    return expected


def _lent(share: LenderShare) -> Lent:
    received = []
    parts = share.parts.select_related("repayment__move").prefetch_related("moves")
    for part in parts.order_by("-pk"):
        arrived = any(move.status == Status.DONE for move in part.moves.all())
        paid_on = part.repayment.move.ended_on
        received.append(Received(paid_on, part.principal, part.interest, arrived))
    # After a write-off nothing is expected any more. What still comes makes the loss smaller.
    was_written_off = share.loan.status == Loan.Status.WRITTEN_OFF
    expected, now = [] if was_written_off else _expected(share.loan, share), today()
    there = [item for item in received if item.has_arrived]
    on_its_way = sum((item.amount for item in received if not item.has_arrived), NOTHING)
    totals = Totals(
        lent=share.amount,
        received=sum((item.amount for item in there), NOTHING),
        interest=sum((item.interest for item in there), NOTHING),
        to_come=on_its_way + sum((amount for _, amount in expected), NOTHING),
        late=sum((amount for day, amount in expected if day < now), NOTHING),
        lost=share.amount - sum((item.principal for item in received), NOTHING)
        if was_written_off
        else NOTHING,
    )
    next_date, next_amount = expected[0] if expected else (None, None)
    return Lent(share.pledge, share.loan, totals, received, next_date, next_amount)


def portfolio(user) -> Portfolio:
    """Everything this person has lent, also in loans that are closed. The newest first."""
    result = Portfolio()
    shares = LenderShare.objects.filter(lender=user).select_related(
        "loan__request__user__registration__personal", "pledge"
    )
    for share in shares.order_by("-pk"):
        lent = _lent(share)
        result.loans.append(lent)
        result.totals.add(lent.totals)
    return result


def lent_loan(user, pledge_id) -> Lent | None:
    share = (
        LenderShare.objects.filter(lender=user, pledge=pledge_id)
        .select_related("loan__request__user__registration__personal", "pledge")
        .first()
    )
    return _lent(share) if share else None
