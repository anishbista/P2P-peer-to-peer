"""Loans that run. Mifos works out every payment; we keep a copy of its table."""

from datetime import date
from decimal import Decimal

from django.db import connection, transaction
from django.db.models import Sum

from core.services import record
from integrations import services as integrations
from integrations.mifos.interface import MifosRefused, MifosUnavailable
from los.models import BorrowRequest

from .models import Instalment, Loan

# Still owed, so it counts towards the limits.
RUNNING = [Loan.Status.ACTIVE]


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


def _running(user):
    return Loan.objects.filter(borrower=user, status__in=RUNNING)


def owed_by(user) -> Decimal:
    """What a borrower still has to pay back, without interest. Nothing is repaid before step 11."""
    return _running(user).aggregate(total=Sum("amount"))["total"] or Decimal(0)


def monthly_of(user) -> Decimal:
    """The monthly payments of all running loans of a borrower."""
    return _running(user).aggregate(total=Sum("monthly_amount"))["total"] or Decimal(0)


def forget_loans(ids):
    """For "Reset demo" only. The database refuses this delete without the switch."""
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL p2p.demo_reset = 'on'")
        Instalment.objects.filter(loan__in=ids).delete()
        Loan.objects.filter(pk__in=ids).delete()
        cursor.execute("SET LOCAL p2p.demo_reset = 'off'")
