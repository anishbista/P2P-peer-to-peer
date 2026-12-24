"""Loans that run. Mifos works out every payment; we keep a copy of its table."""

from datetime import date
from decimal import Decimal

from django.db import connection, transaction
from django.db.models import F, OuterRef, Q, Subquery, Sum

from core.clock import today
from core.exceptions import Conflict
from core.services import platform_settings, record
from integrations import services as integrations
from integrations.mifos.interface import MifosRefused, MifosUnavailable
from los.models import BorrowRequest

from .models import Instalment, Loan
from .signals import loan_moved

Status = Loan.Status
# Lenders expect money from it, so it counts towards their limits.
RUNNING = [Status.ACTIVE, Status.LATE, Status.DEFAULTED]
# The borrower owes it. After a write-off they still do.
OWED = [*RUNNING, Status.WRITTEN_OFF]


def open_loan(request: BorrowRequest, *, paid_on: date) -> Loan:
    """The bank confirmed that the borrower was paid. Call inside that transaction."""
    loan = Loan.objects.create(
        id=request.pk,
        request=request,
        borrower=request.user,
        amount=request.amount,
        rate_pct=request.rate_pct,
        term_months=request.term_months,
        monthly_amount=request.monthly_amount,
        paid_out_on=paid_on,
    )
    record(None, "loan.status", str(loan), new=str(loan.status))
    integrations.queue_loan(
        str(loan.pk),
        user_id=loan.borrower_id,
        amount=loan.amount,
        rate_pct=loan.rate_pct,
        months=loan.term_months,
        on=paid_on,
    )
    return loan


def move(loan: Loan, new: str, *, note: str = "", actor=None):
    """The only way a loan gets another status. The caller holds the lock of the borrow request."""
    old = loan.status
    if new not in Loan.MOVES.get(old, set()):
        raise Conflict("move_not_allowed", "This loan can no longer be changed like that.")
    loan.status = new
    loan.closed_on = today() if new == Status.CLOSED else None
    loan.save(update_fields=["status", "closed_on"])
    record(actor, "loan.status", str(loan), old=str(old), new=str(new), note=note)
    loan_moved.send(Loan, loan=loan, old=old)


def copy_schedules():
    """Copy the final table of each loan that is open in Mifos now. Safe to run at any time."""
    for loan in Loan.objects.filter(instalments=None):
        if not integrations.loan_was_sent(str(loan.pk)):
            continue
        try:
            found = integrations.loan_in_mifos(str(loan.pk))
        except (MifosUnavailable, MifosRefused):
            return  # next time
        if found and found.is_active:
            _save_schedule(loan, found.schedule)


@transaction.atomic
def _save_schedule(loan: Loan, schedule):
    loan = Loan.objects.select_for_update().get(pk=loan.pk)
    if loan.instalments.exists():  # someone else was faster
        return
    Instalment.objects.bulk_create(
        [
            Instalment(
                loan=loan,
                number=item.number,
                due_date=item.due_date,
                principal=item.principal,
                interest=item.interest,
            )
            for item in schedule.instalments
        ]
    )


# --- Late days ---


def with_late_days(loans):
    """Adds `late_since`: the day the oldest unpaid instalment was due, when that is over."""
    # Asked for in time, and only the bank is slow. That is not the borrower's fault.
    in_time = Q(repayments__move__status="ASKED", repayments__made_on__lte=F("due_date"))
    everything_in_time = Q(
        loan__repayments__instalment=None,
        loan__repayments__move__status="ASKED",
        loan__repayments__made_on__lte=F("due_date"),
    )
    unpaid = (
        Instalment.objects.filter(loan=OuterRef("pk"), due_date__lt=today())
        .exclude(repayments__move__status="DONE")
        .exclude(pk__in=Instalment.objects.filter(in_time).values("pk"))
        .exclude(pk__in=Instalment.objects.filter(everything_in_time).values("pk"))
        .order_by("due_date")
    )
    return loans.annotate(late_since=Subquery(unpaid.values("due_date")[:1]))


def late_loans():
    """Every loan that is still owed and has an unpaid instalment, the longest first."""
    owed = with_late_days(Loan.objects.filter(status__in=OWED))
    return owed.exclude(late_since=None).order_by("late_since", "created_at")


def days_since(day: date | None) -> int:
    return (today() - day).days if day else 0


def late_since(loan: Loan) -> date | None:
    return (
        with_late_days(Loan.objects.filter(pk=loan.pk, status__in=OWED))
        .values_list("late_since", flat=True)
        .first()
    )


def days_late(loan: Loan) -> int:
    return days_since(late_since(loan))


def days_late_of(user) -> int | None:
    """Of the borrower's latest loan. None: this person never had a loan here."""
    if not Loan.objects.filter(borrower=user).exists():
        return None
    return days_since(
        late_loans().filter(borrower=user).values_list("late_since", flat=True).first()
    )


def follow_late_days(loan: Loan):
    """Give the loan the status that fits its late days. The caller holds the lock of the borrow
    request. A defaulted loan stays that way until it is paid back or written off."""
    if loan.status not in (Status.ACTIVE, Status.LATE):
        return
    days, longest = days_late(loan), platform_settings()["default_after_days_late"]
    note = f"{days} days late" if days != 1 else "1 day late"
    if days and loan.status == Status.ACTIVE:
        move(loan, Status.LATE, note=note)
    if days > longest:
        move(loan, Status.DEFAULTED, note=note)
    elif not days and loan.status == Status.LATE:
        move(loan, Status.ACTIVE, note="Up to date again")


# --- Of one borrower ---


def _owed(user):
    return Loan.objects.filter(borrower=user, status__in=OWED)


# Of a loan's repayments: those the bank confirmed.
ARRIVED = Q(repayments__move__status="DONE")


def owed_by(user) -> Decimal:
    """What a borrower still has to pay back, without interest."""
    lent = _owed(user).aggregate(total=Sum("amount"))["total"] or Decimal(0)
    repaid = _owed(user).aggregate(total=Sum("repayments__principal", filter=ARRIVED))["total"]
    return lent - (repaid or Decimal(0))


def repaid_count(user) -> int:
    """Loans this person has paid back completely."""
    return Loan.objects.filter(borrower=user, status=Status.CLOSED).count()


def monthly_of(user) -> Decimal:
    """The monthly payments of all loans that a borrower still owes."""
    return _owed(user).aggregate(total=Sum("monthly_amount"))["total"] or Decimal(0)


def forget_loans(ids):
    """For "Reset demo" only. The database refuses this delete without the switch."""
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL p2p.demo_reset = 'on'")
        Instalment.objects.filter(loan__in=ids).delete()
        Loan.objects.filter(pk__in=ids).delete()
        cursor.execute("SET LOCAL p2p.demo_reset = 'off'")
