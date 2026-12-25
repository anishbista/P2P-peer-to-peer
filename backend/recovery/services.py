"""Late loans, and loans that are given up.

Every day each running loan gets the status that fits its late days: the counting is in
`loans.services`. The borrower is reminded in the app, politely and not too often. Nobody else is
ever contacted about it, and lenders hear honestly how their loan is.

Two staff members write a loan off: one asks, another approves. Then each lender has lost the part
of their money that did not come back. The borrower still owes it, and whatever they pay is shared
out as before.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from django.db import connection, transaction
from django.db.models import Sum

from cde.engine import rupees
from core.clock import today
from core.exceptions import Conflict, DomainError, NotAllowed
from core.models import AuditLog
from core.services import platform_settings, record
from integrations import services as integrations
from loans import services as loans
from loans.models import Loan
from los import services as los
from money import services as money
from money.models import LenderShare
from notify import services as notify

from .models import LossRecord, WriteOff

Status = Loan.Status

# --- Every day ---


def daily_work():
    """Count the late days of every loan, and remind who is late. Safe to run at any time."""
    late = set(loans.late_loans().values_list("pk", flat=True))
    known = Loan.objects.filter(status=Status.LATE).values_list("pk", flat=True)
    for pk in late | set(known):
        with transaction.atomic():
            loan = _locked(pk)
            loans.follow_late_days(loan)
            _remind(loan)


def _locked(pk) -> Loan:
    """The loan as it is now. Whoever pays it or writes it off waits until we are done."""
    loan = Loan.objects.select_related("request").get(pk=pk)
    los.locked(loan.request)
    return Loan.objects.select_related("request", "borrower").get(pk=pk)


def _late_amount(loan: Loan) -> Decimal:
    late = [i.amount for i in money.unpaid_instalments(loan) if i.due_date < today()]
    return sum(late, Decimal(0))


def _remind(loan: Loan):
    """On the first late day, and then never more often than every `late_reminder_days`. Not after
    a write-off."""
    since = loans.late_since(loan)
    if not since or loan.status not in (Status.LATE, Status.DEFAULTED):
        return
    if money.is_paying(loan):
        return
    # The news that it is defaulted asks for the money too, so it counts as a reminder.
    last = notify.last_told(loan.borrower, "loan_late", "loan_defaulted", about_id=loan.pk)
    pause = platform_settings()["late_reminder_days"]
    if last is None or (today() - last).days >= pause:
        _tell_borrower(loan, "late", amount=rupees(_late_amount(loan)), until=str(since))


# --- Messages ---


def tell_everyone(loan: Loan, old: str):
    """After every new status of a loan, in the same transaction."""
    longest = str(platform_settings()["default_after_days_late"])
    match loan.status:
        case Status.LATE:  # the borrower gets a reminder instead
            _tell_lenders(loan, "late", until=str(loans.late_since(loan)))
        case Status.ACTIVE:
            _tell_borrower(loan, "caught_up")
            _tell_lenders(loan, "caught_up")
        case Status.DEFAULTED:
            _tell_borrower(loan, "defaulted", days=longest)
            shares, holdings = money.holdings_of(loan)
            for share, holding in zip(shares, holdings, strict=True):
                left = rupees(share.amount - holding.principal)
                _tell_lender(share, "defaulted", days=longest, left=left)


def _tell_borrower(loan: Loan, what: str, **data):
    notify.tell(loan.borrower, f"loan_{what}", about="loan", about_id=loan.pk, **data)


def _tell_lender(share: LenderShare, what: str, **data):
    amount = rupees(share.amount)
    notify.tell(
        share.lender, f"lent_{what}", about="lent", about_id=share.pledge_id, amount=amount, **data
    )


def _tell_lenders(loan: Loan, what: str, **data):
    for share in loan.shares.select_related("lender"):
        _tell_lender(share, what, **data)


# --- Writing off ---


def waiting_for(loan: Loan) -> WriteOff | None:
    return loan.write_offs.filter(status=WriteOff.Status.WAITING).select_related("asked_by").first()


def waiting_for_second(person) -> int:
    """Write-offs that this person may decide, because someone else asked for them."""
    waiting = WriteOff.objects.filter(status=WriteOff.Status.WAITING)
    return waiting.exclude(asked_by=person).count()


def _check_can_write_off(loan: Loan):
    if loan.status == Status.WRITTEN_OFF:
        raise Conflict("already_written_off", "This loan is already written off.")
    if loan.status != Status.DEFAULTED or not loans.days_late(loan):
        longest = platform_settings()["default_after_days_late"]
        text = f"Only a loan that was more than {longest} days late, and is still late, can be written off."
        raise Conflict("not_defaulted", text)
    if money.is_paying(loan):
        text = "The borrower is paying now. Wait for the answer of the bank."
        raise Conflict("payment_under_way", text)


def is_theirs(loan: Loan, person) -> bool:
    """Borrowers and lenders of a loan never decide on it as staff."""
    return loan.borrower_id == person.pk or loan.shares.filter(lender=person).exists()


def _check_person(loan: Loan, actor):
    if is_theirs(loan, actor):
        raise NotAllowed("own_loan", "You borrowed or lent money in this loan. Others must decide.")


def _reason(text: str) -> str:
    if not text.strip():
        raise DomainError("reason_required", "Give a reason.", field="reason")
    return text.strip()[:500]


@transaction.atomic
def ask_write_off(loan: Loan, *, reason: str, actor) -> WriteOff:
    """The first of two people. Nothing changes until another one approves."""
    loan = _locked(loan.pk)
    _check_person(loan, actor)
    if waiting_for(loan):
        raise Conflict("write_off_waiting", "Someone has already asked for this.")
    _check_can_write_off(loan)
    write_off = WriteOff.objects.create(
        loan=loan,
        reason=_reason(reason),
        amount=money.principal_left(loan),
        days_late=loans.days_late(loan),
        asked_by=actor,
        asked_on=today(),
    )
    note = f"NPR {rupees(write_off.amount)}. {write_off.reason}"[:500]
    record(actor, "write_off.asked", str(loan), new=str(write_off.status), note=note)
    return write_off


def _waiting(pk: int) -> tuple[Loan, WriteOff]:
    found = WriteOff.objects.filter(pk=pk).first()
    loan = found and _locked(found.loan_id)
    write_off = loan and waiting_for(loan)
    if not write_off or write_off.pk != pk:
        raise Conflict("write_off_decided", "This was already decided.")
    return loan, write_off


def _decide(write_off: WriteOff, status: str, *, note: str = "", actor):
    write_off.status = status
    write_off.decided_by, write_off.decided_on = actor, today()
    write_off.decision_note = note
    write_off.save()


@transaction.atomic
def approve_write_off(pk: int, *, amount: Decimal, actor) -> WriteOff:
    """The second person. `amount` is the loss they saw and agreed to."""
    loan, write_off = _waiting(pk)
    _check_person(loan, actor)
    # Without a known first person nobody can tell whether this is a second one.
    if write_off.asked_by_id in (None, actor.pk):
        raise NotAllowed("own_write_off", "Another person must approve what you asked for.")
    _check_can_write_off(loan)
    lost = money.principal_left(loan)
    if amount != lost:
        raise Conflict("amount_changed", "The amount has changed. Look at it again.")
    write_off.amount, write_off.days_late = lost, loans.days_late(loan)
    _decide(write_off, WriteOff.Status.APPROVED, actor=actor)
    losses = _share_loss(write_off)
    note = f"NPR {rupees(lost)}. {write_off.reason}"[:500]
    record(actor, "write_off.approved", str(loan), new=str(write_off.status), note=note)
    loans.move(loan, Status.WRITTEN_OFF, note=f"NPR {rupees(lost)} lost", actor=actor)
    integrations.queue_write_off(str(loan.pk), user_id=loan.borrower_id, on=today())
    _tell_borrower(loan, "written_off", amount=rupees(lost))
    for loss in losses:
        _tell_lender(loss.share, "written_off", lost=rupees(loss.amount))
    return write_off


def _share_loss(write_off: WriteOff) -> list[LossRecord]:
    """Each lender loses the part of their money that has not come back. Every repayment was split
    by share to the paisa, so what is left is by share too, and nothing needs rounding."""
    shares, holdings = money.holdings_of(write_off.loan)
    losses = [
        LossRecord(write_off=write_off, share=share, amount=share.amount - holding.principal)
        for share, holding in zip(shares, holdings, strict=True)
    ]
    if sum(loss.amount for loss in losses) != write_off.amount:
        raise ValueError(f"The losses of {write_off} do not add up.")
    return LossRecord.objects.bulk_create(losses)


@transaction.atomic
def reject_write_off(pk: int, *, reason: str, actor) -> WriteOff:
    """The loan stays as it is. The person who asked can take it back this way too."""
    loan, write_off = _waiting(pk)
    _check_person(loan, actor)
    _decide(write_off, WriteOff.Status.REJECTED, note=_reason(reason), actor=actor)
    note = write_off.decision_note
    record(actor, "write_off.rejected", str(loan), new=str(write_off.status), note=note)
    return write_off


# --- What staff see ---


@dataclass(frozen=True)
class LateLoan:
    loan: Loan
    days: int
    late: Decimal  # should have been paid by now, with interest
    left: Decimal  # of the money lent
    is_waiting: bool  # for the second person


@dataclass(frozen=True)
class Group:
    key: str
    label: str
    loans: list[LateLoan]

    @property
    def left(self) -> Decimal:
        return sum((item.left for item in self.loans), Decimal(0))


def _with_people(found):
    return found.select_related("borrower__registration__personal", "request")


def _late_loan(loan: Loan, days: int) -> LateLoan:
    waiting = waiting_for(loan) is not None
    return LateLoan(loan, days, _late_amount(loan), money.principal_left(loan), waiting)


@dataclass(frozen=True)
class DayRange:
    key: str
    label: str
    first: int
    last: int | None  # None: no end

    def __contains__(self, days: int) -> bool:
        return self.first <= days and (self.last is None or days <= self.last)


def day_ranges() -> list[DayRange]:
    """How staff group late loans, from the settings."""
    limits = platform_settings()
    first, second = limits["late_group_days"], limits["default_after_days_late"]
    return [
        DayRange("first", f"1 to {first} days", 1, first),
        DayRange("second", f"{first + 1} to {second} days", first + 1, second),
        DayRange("third", f"More than {second} days", second + 1, None),
    ]


def late_groups() -> list[Group]:
    """The late loans by their days, and those that were written off. The longest late first."""
    late = [
        _late_loan(loan, loans.days_since(loan.late_since))
        for loan in _with_people(loans.late_loans()).exclude(status=Status.WRITTEN_OFF)
    ]
    written_off = _with_people(loans.with_late_days(Loan.objects.filter(status=Status.WRITTEN_OFF)))
    return [
        *(
            Group(span.key, span.label, [item for item in late if item.days in span])
            for span in day_ranges()
        ),
        Group(
            "written_off",
            "Written off",
            [_late_loan(loan, loans.days_since(loan.late_since)) for loan in written_off],
        ),
    ]


def total_written_off() -> Decimal:
    """Of all loans, as it was on the day of each write-off."""
    return LossRecord.objects.aggregate(total=Sum("amount"))["total"] or Decimal(0)


@dataclass(frozen=True)
class Holder:
    """One lender of the loan."""

    share: LenderShare
    back: Decimal  # of the money lent, without interest
    left: Decimal


@dataclass(frozen=True)
class LateLoanPage:
    late: LateLoan
    since: date | None
    lenders: list[Holder]
    lenders_left: Decimal
    write_offs: list[WriteOff]  # the newest first
    waiting: WriteOff | None
    problem: str  # why it cannot be written off now
    history: list[AuditLog]


def page_of(pk) -> LateLoanPage | None:
    loan = _with_people(Loan.objects.filter(pk=pk)).first()
    if loan is None:
        return None
    shares, holdings = money.holdings_of(loan)
    lenders = [
        Holder(share, holding.principal, share.amount - holding.principal)
        for share, holding in zip(shares, holdings, strict=True)
    ]
    try:
        problem = ""
        _check_can_write_off(loan)
    except Conflict as error:
        problem = error.message
    return LateLoanPage(
        late=_late_loan(loan, loans.days_late(loan)),
        since=loans.late_since(loan),
        lenders=lenders,
        lenders_left=sum((item.left for item in lenders), Decimal(0)),
        write_offs=list(loan.write_offs.select_related("asked_by", "decided_by")),
        waiting=waiting_for(loan),
        problem=problem,
        history=list(AuditLog.objects.filter(target=str(loan), action="loan.status")),
    )


# --- Reset demo ---


def forget_write_offs(users):
    """For "Reset demo" only, before the money goes. The database refuses this delete without the
    switch."""
    lent = LenderShare.objects.filter(lender__in=users).values("loan")
    ids = list(Loan.objects.filter(borrower__in=users).values_list("pk", flat=True))
    ids += list(Loan.objects.filter(pk__in=lent).values_list("pk", flat=True))
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL p2p.demo_reset = 'on'")
        LossRecord.objects.filter(write_off__loan__in=ids).delete()
        WriteOff.objects.filter(loan__in=ids).delete()
        cursor.execute("SET LOCAL p2p.demo_reset = 'off'")
