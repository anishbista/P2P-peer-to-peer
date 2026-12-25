"""Funding, payout and paying back. The bank is a mock; the books in Mifos follow.

The order: the borrower pays the fee, every lender sends their share to Lenders' escrow, the
borrower is paid, the loan starts. If anything fails, everything goes back.

Then the borrower pays into Borrowers' escrow, and each lender gets their part of it at once.

Nothing counts before the bank confirms it. Each move is asked for with its own id as the key, so
asking again is harmless, and a message that comes twice changes nothing. Whoever changes a move
first locks the borrow request.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import connection, transaction
from django.db.models import Q, Sum

from agreements import services as agreements
from cde.engine import rupees
from core.clock import today
from core.exceptions import Conflict
from core.models import AuditLog
from core.services import platform_settings, record
from integrations import services as integrations
from integrations.mifos.interface import (
    BORROWERS_ESCROW,
    ESCROW_ACCOUNTS,
    ESCROW_DEPOSIT,
    ESCROW_WITHDRAWAL,
    LENDERS_ESCROW,
    MifosRefused,
    MifosUnavailable,
    Payoff,
)
from integrations.outside.interface import PaymentMessage, Service, ServiceUnavailable
from loans import services as loans
from loans.models import Instalment, Loan
from los import services as los
from los.models import BorrowRequest
from market.models import Pledge
from notify import services as notify
from payment_accounts import services as payment_accounts

from .models import BankMessage, LenderPart, LenderShare, MoneyMove, Repayment
from .split import Holding, split

Kind, Status, Outcome = MoneyMove.Kind, MoneyMove.Status, BankMessage.Outcome
Borrow = BorrowRequest.Status
# How the bank names our own account, for the fee.
PLATFORM = "platform"
# Kinds that the person of the move pays. The others go to that person.
PAID_BY_PERSON = (Kind.FEE, Kind.SHARE, Kind.REPAYMENT)
# {account: {kind: what it does to the balance}}. Fees never touch escrow.
ESCROW_KINDS = {
    LENDERS_ESCROW: {Kind.SHARE: 1, Kind.PAYOUT: -1, Kind.REFUND: -1},
    BORROWERS_ESCROW: {Kind.REPAYMENT: 1, Kind.PAYBACK: -1},
}
OPEN = (Status.DUE, Status.ASKED)
# Who moves money for us. A wallet comes here once people can add one.
SERVICES = (Service.BANK,)


# --- What happens to a borrow request ---


def follow(request: BorrowRequest):
    """Runs after every move of a borrow request, in the same transaction."""
    if request.status == Borrow.FUNDING:
        _start(request)
    elif request.status == Borrow.REFUNDED:
        _give_everything_back(request)


def _days_to_pay() -> date:
    return today() + timedelta(days=platform_settings()["funding_days"])


def _start(request: BorrowRequest):
    """Everyone has signed. The fee comes first, so no share waits in escrow for it."""
    if request.fee > 0:
        fee = MoneyMove.objects.create(
            request=request,
            kind=Kind.FEE,
            person=request.user,
            amount=request.fee,
            status=Status.DUE,
            pay_until=_days_to_pay(),
        )
        _tell_due(fee)
    else:
        _ask_lenders(request)


def _ask_lenders(request: BorrowRequest):
    until = _days_to_pay()
    pledges = Pledge.objects.filter(listing__request=request, status=Pledge.Status.ACTIVE)
    for pledge in pledges.select_related("lender").order_by("created_at"):
        share = MoneyMove.objects.create(
            request=request,
            kind=Kind.SHARE,
            person=pledge.lender,
            pledge=pledge,
            amount=pledge.amount,
            status=Status.DUE,
            pay_until=until,
        )
        _tell_due(share)


# --- One move ---


def _set(move: MoneyMove, status: str, *, actor=None):
    """The only way a move gets another status. The caller holds the lock of the request."""
    old, move.status = move.status, status
    if status == Status.ASKED:
        move.asked_on = today()
    else:
        move.ended_on = today()
    move.save(update_fields=["status", "asked_on", "ended_on", "account"])
    note = f"{move.get_kind_display()}, NPR {rupees(move.amount)}"
    record(actor, "money.status", str(move), old=str(old), new=str(status), note=note)


def _ask(
    request: BorrowRequest, kind: str, person, amount: Decimal, *, actor=None, **about
) -> MoneyMove:
    """A transfer that starts now. `work` hands it to the bank. `about`: what it belongs to."""
    about.setdefault("account", payment_accounts.account_of(person))
    move = MoneyMove.objects.create(
        request=request,
        kind=kind,
        person=person,
        amount=amount,
        status=Status.ASKED,
        asked_on=today(),
        **about,
    )
    note = f"{move.get_kind_display()}, NPR {rupees(move.amount)}"
    record(actor, "money.status", str(move), new=str(move.status), note=note)
    return move


@transaction.atomic
def send(move: MoneyMove, *, actor) -> MoneyMove:
    """The person pressed "Send". The bank hears of it after this is saved."""
    request = los.locked(move.request)
    move = MoneyMove.objects.select_related("person", "request").get(pk=move.pk)
    if request.status != Borrow.FUNDING or move.status != Status.DUE or move.pay_until < today():
        raise Conflict("payment_not_due", "This payment is not needed now.")
    move.account = payment_accounts.needed_from(move.person)
    _set(move, Status.ASKED, actor=actor)
    transaction.on_commit(work, robust=True)
    return move


def _accounts(move: MoneyMove) -> tuple[str, str]:
    """(payer, payee) as the bank names them."""
    person = integrations.bank_account(move.person)
    ours = PLATFORM if move.kind in (Kind.FEE, Kind.FEE_REFUND) else _escrow_of(move)
    return (person, ours) if move.kind in PAID_BY_PERSON else (ours, person)


def _escrow_of(move: MoneyMove) -> str:
    return next(name for name, kinds in ESCROW_KINDS.items() if move.kind in kinds)


# --- The bank ---


def work():
    """Hand over what we ask for, and act on what comes back, until nothing new happens.

    Safe to run at any time and by several programs at once.
    """
    for _ in range(10):  # far more than one loan needs; the rest comes the next time
        _hand_over()
        if not sum(_read_messages(service) for service in SERVICES):
            break


def _hand_over():
    """Every move without an answer, also when it was handed over before: the key stays the same."""
    for move in MoneyMove.objects.filter(status=Status.ASKED).select_related("person", "account"):
        payer, payee = _accounts(move)
        try:
            integrations.request_payment(
                move.service, key=str(move.pk), payer=payer, payee=payee, amount=move.amount
            )
        except ServiceUnavailable:
            continue  # it stays ASKED, so the next run tries again


@transaction.atomic
def _read_messages(service: Service) -> int:
    try:
        messages = integrations.payment_messages(service)
    except ServiceUnavailable:
        return 0
    for message in messages:
        _receive(service, message)
    return len(messages)


def _receive(service: Service, message: PaymentMessage):
    """Save the message as it came, and act on it once."""
    move = MoneyMove.objects.filter(pk=_as_id(message.key)).select_related("request").first()
    if move:
        los.locked(move.request)
        move = MoneyMove.objects.select_related("request", "person", "pledge").get(pk=move.pk)
    if move is None or move.service != service:
        move, outcome = None, Outcome.UNKNOWN
    elif move.status != Status.ASKED:
        outcome = Outcome.REPEATED
    elif message.amount != move.amount:
        outcome = Outcome.WRONG_AMOUNT
    else:
        outcome = Outcome.USED
    BankMessage.objects.create(
        service=service,
        key=message.key[:64],
        move=move,
        succeeded=message.succeeded,
        amount=message.amount,
        outcome=outcome,
        received_on=today(),
    )
    if outcome == Outcome.USED:
        _set(move, Status.DONE if message.succeeded else Status.FAILED)
        _act_on(move)


def _as_id(key: str):
    try:
        return MoneyMove._meta.pk.to_python(key)
    except ValidationError:
        return None  # not one of our keys


def _act_on(move: MoneyMove):
    request, done = move.request, move.status == Status.DONE
    stopped = request.status != Borrow.FUNDING
    match move.kind:
        case Kind.FEE if done and stopped:
            _give_back(move)
        case Kind.FEE if done:
            _ask_lenders(request)
        case Kind.FEE if not stopped:
            _offer_again(move)
        case Kind.SHARE if done:
            _book(ESCROW_DEPOSIT, move)
            _give_back(move) if stopped else _share_arrived(request)
        case Kind.SHARE if not stopped:
            los.move(request, Borrow.REFUNDED, note="A lender's transfer failed")
        case Kind.SHARE:
            _tell_lender(move.pledge, "failed")
        case Kind.PAYOUT if done:
            _book(ESCROW_WITHDRAWAL, move)
            _start_loan(request, paid_on=move.ended_on)
        case Kind.PAYOUT:
            los.move(request, Borrow.REFUNDED, note="The payout failed")
        case Kind.REFUND if done:
            _book(ESCROW_WITHDRAWAL, move)
            _tell_lender(move.pledge, "refunded")
        case Kind.REPAYMENT if done:
            _book(ESCROW_DEPOSIT, move)
            _repayment_arrived(move)
        case Kind.REPAYMENT:
            _tell_loan(move.repayment.loan, "payment_failed", amount=rupees(move.amount))
        case Kind.PAYBACK if done:
            _book(ESCROW_WITHDRAWAL, move)
            _tell_lent(move.part)


def _book(kind: str, move: MoneyMove):
    """The books follow the money: the same entry in Mifos, through the outbox."""
    integrations.queue_escrow_move(
        kind,
        account=_escrow_of(move),
        amount=move.amount,
        on=move.ended_on,
        reference=str(move.pk),
    )


def _offer_again(fee: MoneyMove):
    """The bank said no. The borrower may try again until the last day."""
    MoneyMove.objects.create(
        request=fee.request,
        kind=Kind.FEE,
        person=fee.person,
        amount=fee.amount,
        status=Status.DUE,
        pay_until=fee.pay_until,
    )


# --- Funding ---


def _share_arrived(request: BorrowRequest):
    shares = MoneyMove.objects.filter(request=request, kind=Kind.SHARE)
    if not shares.exclude(status=Status.DONE).exists():
        _pay_out(request)
        return
    # Money may stay in escrow for a day, so from the first share on the others must hurry.
    until = min(shares.filter(status=Status.DONE).values_list("ended_on", flat=True))
    until += timedelta(days=platform_settings()["escrow_max_days"])
    for late in shares.filter(status__in=OPEN, pay_until__gt=until).select_related("person"):
        late.pay_until = until
        late.save(update_fields=["pay_until"])
        if late.status == Status.DUE:
            _tell_due(late)


def _may_go_on(request: BorrowRequest) -> bool:
    """The borrower can have been blocked, or the legal cap switched back on, since."""
    return request.user.is_active and request.rate_pct <= platform_settings()["max_rate_pct"]


def _pay_out(request: BorrowRequest):
    if _may_go_on(request):
        _ask(request, Kind.PAYOUT, request.user, request.amount)
    else:
        los.move(request, Borrow.REFUNDED, note="The loan is not allowed any more")


def _start_loan(request: BorrowRequest, *, paid_on: date):
    """The borrower has the money. From here on it is a loan."""
    loan = loans.open_loan(request, paid_on=paid_on)
    pledges = Pledge.objects.filter(listing__request=request, status=Pledge.Status.ACTIVE)
    pledges = list(pledges.select_related("lender").order_by("created_at"))
    if sum(pledge.amount for pledge in pledges) != loan.amount:
        raise ValueError(f"The shares of {loan} do not add up.")
    LenderShare.objects.bulk_create(
        LenderShare(loan=loan, lender=pledge.lender, pledge=pledge, amount=pledge.amount)
        for pledge in pledges
    )
    los.move(request, Borrow.PAID_OUT, note="The bank paid the borrower")
    _tell_borrower(request, "paid", request.amount)
    for pledge in pledges:
        _tell_lender(pledge, "lent")


# --- Giving back ---


def _give_everything_back(request: BorrowRequest):
    """The loan will not happen. What is still on its way goes back when it arrives."""
    moves = MoneyMove.objects.filter(request=request).select_related("person", "pledge")
    if moves.filter(kind=Kind.PAYOUT, status__in=[Status.ASKED, Status.DONE]).exists():
        raise Conflict("payout_on_its_way", "The borrower is being paid. It cannot be stopped.")
    told = set()
    for move in moves.filter(kind__in=[Kind.FEE, Kind.SHARE]):
        if move.status == Status.DUE:
            _set(move, Status.DROPPED)
            continue
        if move.status == Status.DONE:
            _give_back(move)
        if move.kind == Kind.SHARE:
            _tell_lender(move.pledge, "failed" if move.status == Status.FAILED else "refund")
            told.add(move.pledge_id)
    for pledge in Pledge.objects.filter(listing__request=request).exclude(pk__in=told):
        if pledge.status != Pledge.Status.CANCELLED:
            _tell_lender(pledge, "returned")
    _tell_borrower(request, "refunded", request.amount)


def _give_back(move: MoneyMove) -> MoneyMove:
    kind = Kind.FEE_REFUND if move.kind == Kind.FEE else Kind.REFUND
    about = {"pledge": move.pledge, "gives_back": move}
    if move.account:  # back to where it came from, also when they use another one now
        about["account"] = move.account
    return _ask(move.request, kind, move.person, move.amount, **about)


@transaction.atomic
def try_again(pk, *, actor) -> MoneyMove:
    """Finance press "Try again" for money that did not reach a person. The failed transfer stays
    as it is."""
    failed = MoneyMove.objects.filter(pk=pk).select_related("request").first()
    if failed is None:
        raise Conflict("nothing_to_retry", "This transfer does not need a new try.")
    los.locked(failed.request)
    failed = MoneyMove.objects.select_related(
        "gives_back__person", "gives_back__pledge", "part__share__lender", "request"
    ).get(pk=pk)
    if failed not in undelivered():
        raise Conflict("nothing_to_retry", "This transfer does not need a new try.")
    if failed.part:
        move = _pay_lender(failed.request, failed.part)
    else:
        move = _give_back(failed.gives_back)
    record(actor, "money.retried", str(failed), new=str(move))
    transaction.on_commit(work, robust=True)
    return move


def undelivered() -> list[MoneyMove]:
    """Money in escrow or with us that failed to reach its person, and nothing is under way for
    it: refunds, and lenders' parts of a repayment. The latest try of each."""
    outgoing = MoneyMove.objects.filter(kind__in=[Kind.REFUND, Kind.FEE_REFUND, Kind.PAYBACK])
    under_way = set(outgoing.exclude(status=Status.FAILED).values_list("gives_back_id", "part_id"))
    failed = outgoing.filter(status=Status.FAILED).select_related(
        "person__registration__personal", "request"
    )
    latest = {}
    for move in failed.order_by("created_at"):
        if (move.gives_back_id, move.part_id) not in under_way:
            latest[move.gives_back_id, move.part_id] = move
    return list(latest.values())


# --- Paying back ---


def _repaid(loan: Loan):
    """The repayments that the bank confirmed."""
    return loan.repayments.filter(move__status=Status.DONE)


def principal_left(loan: Loan) -> Decimal:
    repaid = _repaid(loan).aggregate(total=Sum("principal"))["total"]
    return loan.amount - (repaid or Decimal(0))


def unpaid_instalments(loan: Loan) -> list[Instalment]:
    """The oldest first. None once the loan is closed."""
    if loan.status == Loan.Status.CLOSED:
        return []
    paid = _repaid(loan).exclude(instalment=None).values("instalment")
    return list(loan.instalments.exclude(pk__in=paid).order_by("number"))


@dataclass(frozen=True)
class Next:
    """The instalment to pay now, or the one that comes."""

    instalment: Instalment
    # The first day it can be paid: the day after the one before it was due.
    opens_on: date
    is_under_way: bool

    @property
    def can_pay(self) -> bool:
        return not self.is_under_way and self.opens_on <= today()

    @property
    def is_late(self) -> bool:
        return self.instalment.due_date < today()


def is_paying(loan: Loan) -> bool:
    """A repayment was asked for, and the bank has not confirmed it yet."""
    return loan.repayments.filter(move__status=Status.ASKED).exists()


def next_payment(loan: Loan) -> Next | None:
    unpaid = unpaid_instalments(loan)
    if not unpaid:
        return None
    first = unpaid[0]
    before = loan.instalments.filter(number=first.number - 1).first()
    opens = before.due_date + timedelta(days=1) if before else loan.paid_out_on
    return Next(first, opens, is_paying(loan))


def pays_off_from(loan: Loan) -> date | None:
    """The first day the whole loan can be paid back at once. None: not now.

    After an instalment was paid before its day, Mifos counts a part of its interest as principal
    until that day. So we wait for that day, or lenders would not get back exactly their share.
    """
    if not unpaid_instalments(loan) or is_paying(loan):
        return None
    if loan.status == Loan.Status.WRITTEN_OFF:
        return None  # Mifos closed it, so it has no such amount. Instalments can still be paid.
    last = _repaid(loan).order_by("-instalment__number").first()
    return max(today(), last.instalment.due_date) if last else today()


def payoff_of(loan: Loan) -> Payoff:
    """What closes the loan today. Mifos works it out, with the interest up to today."""
    opens = pays_off_from(loan)
    if opens is None:
        raise Conflict("payment_not_due", "This payment is not needed now.")
    if opens > today():
        text = f"You can pay everything back from {opens} on."
        raise Conflict("payoff_not_yet", text)
    not_ready = Conflict("books_not_ready", "Your last payment is still being booked. Try later.")
    if not integrations.loan_is_up_to_date(loan.borrower_id):
        raise not_ready
    payoff = integrations.payoff_in_mifos(str(loan.pk), today())
    if payoff.principal != principal_left(loan):
        raise not_ready  # the lenders must get exactly their share back
    return payoff


def _to_pay(loan: Loan) -> tuple[BorrowRequest, Loan]:
    """Whoever pays or closes this loan waits here for the others."""
    request = los.locked(loan.request)
    return request, Loan.objects.select_related("borrower").get(pk=loan.pk)


def _start_repayment(request, loan: Loan, *, instalment=None, owed: Instalment | Payoff, actor):
    account = payment_accounts.needed_from(loan.borrower)
    repayment = Repayment.objects.create(
        loan=loan,
        instalment=instalment,
        principal=owed.principal,
        interest=owed.interest,
        made_on=today(),
    )
    _ask(
        request,
        Kind.REPAYMENT,
        loan.borrower,
        repayment.amount,
        actor=actor,
        repayment=repayment,
        account=account,
    )
    transaction.on_commit(work, robust=True)
    return repayment


@transaction.atomic
def pay_instalment(loan: Loan, *, number: int, actor) -> Repayment:
    """The borrower pressed "Pay now". Always the oldest unpaid instalment, and all of it."""
    request, loan = _to_pay(loan)
    due = next_payment(loan)
    if due is None or not due.can_pay or due.instalment.number != number:
        raise Conflict("payment_not_due", "This payment is not needed now.")
    return _start_repayment(
        request, loan, instalment=due.instalment, owed=due.instalment, actor=actor
    )


@transaction.atomic
def pay_off(loan: Loan, *, amount: Decimal, actor) -> Repayment:
    """Everything that is left, at once. `amount` is what the borrower saw and agreed to."""
    request, loan = _to_pay(loan)
    payoff = payoff_of(loan)
    if payoff.amount != amount:
        raise Conflict("amount_changed", "The amount has changed. Look at it again.")
    return _start_repayment(request, loan, owed=payoff, actor=actor)


def _repayment_arrived(move: MoneyMove):
    """The bank confirmed it. Mifos books it on the loan, and every lender gets their part."""
    repayment = move.repayment
    loan = repayment.loan
    closes_early = repayment.instalment is None
    was_written_off = loan.status == Loan.Status.WRITTEN_OFF
    integrations.queue_repayment(
        str(loan.pk),
        user_id=loan.borrower_id,
        amount=move.amount,
        # The interest was counted up to the day it was asked for, also when the bank was slow.
        on=repayment.made_on if closes_early else move.ended_on,
        move=str(move.pk),
        closes_early=closes_early,
        was_written_off=was_written_off,
    )
    parts = _share_out(repayment)
    _tell_loan(loan, "payment_arrived", amount=rupees(move.amount))
    for part in parts:
        if part.amount:
            _pay_lender(move.request, part)
    if principal_left(loan) == 0:
        if not was_written_off:  # that stays, for staff and for Mifos
            note = "Paid back early" if closes_early else "Every instalment is paid"
            loans.move(loan, Loan.Status.CLOSED, note=note)
        _tell_loan(loan, "closed", amount=rupees(loan.amount))
        for part in parts:
            _tell_lent_closed(part.share)
    elif loan.status == Loan.Status.LATE:
        loans.follow_late_days(loan)


def holdings_of(loan: Loan) -> tuple[list[LenderShare], list[Holding]]:
    """Who owns what of a loan, and what they got back so far. Always in the same order."""
    shares = list(
        loan.shares.select_related("lender", "pledge")
        .annotate(got_principal=Sum("parts__principal"), got_interest=Sum("parts__interest"))
        .order_by("pk")
    )
    return shares, [
        Holding(share.amount, share.got_principal or Decimal(0), share.got_interest or Decimal(0))
        for share in shares
    ]


def _share_out(repayment: Repayment) -> list[LenderPart]:
    shares, holdings = holdings_of(repayment.loan)
    parts = split(repayment.principal, repayment.interest, holdings)
    return LenderPart.objects.bulk_create(
        LenderPart(
            repayment=repayment, share=share, principal=part.principal, interest=part.interest
        )
        for share, part in zip(shares, parts, strict=True)
    )


def _pay_lender(request: BorrowRequest, part: LenderPart) -> MoneyMove:
    return _ask(request, Kind.PAYBACK, part.share.lender, part.amount, part=part)


# --- Messages to users ---


def _tell_borrower(request: BorrowRequest, what: str, amount: Decimal, **data):
    notify.tell(
        request.user,
        f"borrow_{what}",
        about="borrow",
        about_id=request.pk,
        amount=rupees(amount),
        **data,
    )


def _tell_lender(pledge: Pledge, what: str, **data):
    notify.tell(
        pledge.lender,
        f"pledge_{what}",
        about="pledge",
        about_id=pledge.pk,
        amount=rupees(pledge.amount),
        **data,
    )


def _tell_loan(loan: Loan, what: str, **data):
    notify.tell(loan.borrower, f"loan_{what}", about="loan", about_id=loan.pk, **data)


def _tell_lent(part: LenderPart):
    was_written_off = part.share.loan.status == Loan.Status.WRITTEN_OFF
    notify.tell(
        part.share.lender,
        "lent_recovered" if was_written_off else "lent_paid",
        about="lent",
        about_id=part.share.pledge_id,
        amount=rupees(part.amount),
        principal=rupees(part.principal),
        interest=rupees(part.interest),
    )


def _tell_lent_closed(share: LenderShare):
    amount = rupees(share.amount)
    notify.tell(share.lender, "lent_closed", about="lent", about_id=share.pledge_id, amount=amount)


def _tell_due(move: MoneyMove):
    """Now, and once a day from tomorrow on: see `_remind`."""
    until = str(move.pay_until)
    if move.kind == Kind.FEE:
        _tell_borrower(move.request, "fee", move.amount, until=until)
    else:
        _tell_lender(move.pledge, "send", until=until)
    move.reminded_on = today()
    move.save(update_fields=["reminded_on"])


# --- Every day ---


def daily_work():
    """Everything that depends on the date or on others. Safe to run at any time."""
    agreements.daily_work()
    work()  # first the messages: a share that arrived today is in time
    _end_late()
    work()
    loans.copy_schedules()
    _remind()
    _remind_borrowers()
    _warn()


def _end_late():
    """Give everything back when someone did not send in time, or the loan may not go on."""
    now = today()
    waiting = BorrowRequest.objects.filter(status=Borrow.FUNDING)
    for pk in waiting.values_list("pk", flat=True):
        with transaction.atomic():
            request = BorrowRequest.objects.select_for_update(of=("self",)).get(pk=pk)
            moves = MoneyMove.objects.filter(request=request)
            on_its_way = moves.filter(kind=Kind.PAYOUT, status__in=[Status.ASKED, Status.DONE])
            if request.status != Borrow.FUNDING or on_its_way.exists():
                continue
            if not _may_go_on(request):
                note = "The loan is not allowed any more"
            elif moves.filter(status__in=OPEN, pay_until__lt=now).exists():
                note = "The money did not come in time"
            else:
                continue
            los.move(request, Borrow.REFUNDED, note=note)


@transaction.atomic
def _remind():
    """Those who did not press "Send" yet."""
    due = (
        MoneyMove.objects.select_for_update(skip_locked=True, of=("self",))
        .filter(Q(reminded_on=None) | Q(reminded_on__lt=today()), status=Status.DUE)
        .select_related("request__user", "pledge__lender")
    )
    for move in due:
        _tell_due(move)


@transaction.atomic
def _remind_borrowers():
    """Some days before an instalment is due, and on the day. Once each."""
    now = today()
    until = now + timedelta(days=platform_settings()["repay_reminder_days"])
    coming = Instalment.objects.filter(
        loan__status__in=loans.RUNNING, due_date__gte=now, due_date__lte=until
    ).exclude(repayments__move__status__in=[Status.ASKED, Status.DONE])
    for loan_id in set(coming.values_list("loan", flat=True)):
        # Locked, so two programs at the same moment do not both remind.
        loan = Loan.objects.select_for_update(skip_locked=True).filter(pk=loan_id).first()
        due = loan and next_payment(loan)
        if not due or due.is_late or due.is_under_way or due.instalment.due_date > until:
            continue
        code = "due_today" if due.instalment.due_date == now else "due_soon"
        day = str(due.instalment.due_date)
        if not notify.was_told(loan.borrower, f"loan_{code}", about_id=loan.pk, until=day):
            _tell_loan(loan, code, amount=rupees(due.instalment.amount), until=day)


@dataclass
class Stay:
    """The money of one loan that is in one of the escrow accounts now."""

    account: str
    request: BorrowRequest
    amount: Decimal = Decimal(0)
    since: date | None = None
    is_overdue: bool = False


def in_escrow() -> list[Stay]:
    """By our own records: money that arrived and has not left yet. The oldest first."""
    left = MoneyMove.objects.filter(kind=Kind.REFUND, status=Status.DONE).values_list(
        "gives_back", flat=True
    )
    paid = MoneyMove.objects.filter(kind=Kind.PAYOUT, status=Status.DONE).values("request")
    shares = (
        MoneyMove.objects.filter(kind=Kind.SHARE, status=Status.DONE)
        .exclude(pk__in=list(left))
        .exclude(request__in=paid)
        .select_related("request__user__registration__personal")
    )
    waiting = [(LENDERS_ESCROW, share.request, share.amount, share.ended_on) for share in shares]
    # Parts of lenders that did not reach them yet.
    delivered = MoneyMove.objects.filter(kind=Kind.PAYBACK, status=Status.DONE).values("part")
    parts = LenderPart.objects.exclude(pk__in=delivered).select_related(
        "repayment__move__request__user__registration__personal"
    )
    for part in parts:
        move = part.repayment.move
        waiting.append((BORROWERS_ESCROW, move.request, part.amount, move.ended_on))

    stays, longest = {}, platform_settings()["escrow_max_days"]
    for account, request, amount, arrived_on in waiting:
        if not amount:
            continue
        stay = stays.setdefault((account, request.pk), Stay(account, request))
        stay.amount += amount
        stay.since = min(stay.since or arrived_on, arrived_on)
        stay.is_overdue = (today() - stay.since).days > longest
    return sorted(stays.values(), key=lambda stay: stay.since)


def _warn():
    """Once a day for each loan whose money is in escrow for too long. The escrow page shows it
    too."""
    now = str(today())
    for stay in in_escrow():
        target = str(stay.request)
        known = AuditLog.objects.filter(action="escrow.overdue", target=target, new_value=now)
        if stay.is_overdue and not known.exists():
            note = f"NPR {rupees(stay.amount)} since {stay.since}"
            record(None, "escrow.overdue", target, new=now, note=note)


# --- What the app shows ---


@dataclass(frozen=True)
class Payment:
    """How far a fee or a share is, for the person who pays it."""

    status: str
    amount: Decimal
    pay_until: date | None
    can_pay: bool
    # The last try did not work, and there is another one.
    failed_before: bool


def _payment(moves: list[MoneyMove], is_funding: bool) -> Payment | None:
    """`moves`: all of one person for one loan, the oldest first."""
    paid = [move for move in moves if move.gives_back_id is None]
    if not paid:
        return None
    last = paid[-1]
    back = [move for move in moves if move.gives_back_id == last.pk]
    status = str(last.status)
    if back:
        status = "REFUNDED" if back[-1].status == Status.DONE else "REFUNDING"
    elif last.status == Status.ASKED and not is_funding:
        status = "REFUNDING"  # it goes back as soon as it arrives
    return Payment(
        status=status,
        amount=last.amount,
        pay_until=last.pay_until,
        can_pay=is_funding and last.status == Status.DUE and last.pay_until >= today(),
        failed_before=any(move.status == Status.FAILED for move in paid[:-1]),
    )


def _oldest_first(moves) -> list[MoneyMove]:
    return sorted(moves, key=lambda move: move.created_at)


def share_payment(pledge: Pledge) -> Payment | None:
    funding = pledge.listing.request.status == Borrow.FUNDING
    return _payment(_oldest_first(pledge.moves.all()), funding)


def fee_payment(request: BorrowRequest) -> Payment | None:
    fees = [m for m in request.moves.all() if m.kind in (Kind.FEE, Kind.FEE_REFUND)]
    return _payment(_oldest_first(fees), request.status == Borrow.FUNDING)


def pay_share(pledge: Pledge, *, actor):
    _pay(MoneyMove.objects.filter(pledge=pledge, kind=Kind.SHARE), actor)


def pay_fee(request: BorrowRequest, *, actor):
    _pay(MoneyMove.objects.filter(request=request, kind=Kind.FEE), actor)


def _pay(moves, actor):
    move = moves.filter(status=Status.DUE).select_related("request").first()
    if move is None:
        raise Conflict("payment_not_due", "This payment is not needed now.")
    send(move, actor=actor)


# --- What Finance sees ---


ESCROW_NAMES = {LENDERS_ESCROW: "Lenders' escrow", BORROWERS_ESCROW: "Borrowers' escrow"}


def balance(account: str = LENDERS_ESCROW) -> Decimal:
    """Of an escrow account, by our own records."""
    signs = ESCROW_KINDS[account]
    totals = (
        MoneyMove.objects.filter(status=Status.DONE, kind__in=signs)
        .values("kind")
        .annotate(total=Sum("amount"))
        .values_list("kind", "total")
    )
    return sum((signs[kind] * total for kind, total in totals), Decimal(0))


@dataclass(frozen=True)
class Compared:
    """One escrow account: our balance beside the one in Mifos."""

    name: str
    ours: Decimal
    in_mifos: Decimal | None  # None: see `problem`
    problem: str
    waiting: int  # entries on the way to Mifos

    @property
    def same(self) -> bool:
        return self.in_mifos == self.ours


def compare_escrow(account: str) -> Compared:
    try:
        in_mifos, problem = integrations.escrow_balance_in_mifos(account), ""
    except (MifosUnavailable, MifosRefused) as error:
        in_mifos, problem = None, error.message
    waiting = integrations.unsent_in_group(account)
    return Compared(ESCROW_NAMES[account], balance(account), in_mifos, problem, waiting)


def escrow_overview() -> dict:
    return {
        "accounts": [compare_escrow(account) for account in ESCROW_ACCOUNTS],
        "stays": in_escrow(),
        "failed": undelivered(),
        "strange": BankMessage.objects.filter(outcome__in=[Outcome.UNKNOWN, Outcome.WRONG_AMOUNT])[
            :20
        ],
        "longest": platform_settings()["escrow_max_days"],
    }


def moves(status: str = ""):
    """All transfers, the newest first."""
    found = MoneyMove.objects.select_related("person__registration__personal", "request")
    return found.filter(status=status) if status in Status.values else found


# --- Reset demo ---


def forget_money(users):
    """For "Reset demo" only, before everything else goes. The database refuses this delete
    without the switch."""
    theirs = Q(user__in=users) | Q(moves__person__in=users)
    requests = list(BorrowRequest.objects.filter(theirs).values_list("pk", flat=True).distinct())
    # What is in escrow leaves the books too, or the balance in Mifos would never be zero again.
    for stay in in_escrow():
        if stay.request.pk in requests:
            integrations.queue_escrow_move(
                ESCROW_WITHDRAWAL,
                account=stay.account,
                amount=stay.amount,
                on=today(),
                reference=f"r-{stay.request.pk}",
            )
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL p2p.demo_reset = 'on'")
        theirs = MoneyMove.objects.filter(request__in=requests)
        BankMessage.objects.filter(move__in=theirs).delete()
        theirs.exclude(gives_back=None).delete()
        theirs.delete()
        LenderPart.objects.filter(share__loan__in=requests).delete()
        Repayment.objects.filter(loan__in=requests).delete()
        LenderShare.objects.filter(loan__in=requests).delete()
        cursor.execute("SET LOCAL p2p.demo_reset = 'off'")
    loans.forget_loans(requests)
