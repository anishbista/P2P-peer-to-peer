"""The daily check, the figures of each month, and downloads. Counting is in `figures.py`, comparing
in `checks.py`, and the files in `exports.py`."""

from datetime import date, timedelta

from django.db import connection, transaction
from django.utils import timezone

from core.clock import today
from core.services import actor_name, record
from loans.models import Loan

from . import checks, figures
from .models import DailyCheck, MonthlyFigure

Result = DailyCheck.Result
# When not everything could be compared, the check looks again after this pause.
LOOK_AGAIN_AFTER = timedelta(hours=1)


# --- The daily check ---


def run_check(*, actor=None) -> DailyCheck:
    """Compare everything now, and save what was found."""
    equal, findings = checks.run()
    levels = {finding["level"] for finding in findings}
    if checks.PROBLEM in levels:
        result = Result.PROBLEM
    else:
        result = Result.UNKNOWN if levels else Result.GOOD
    with transaction.atomic():
        check = DailyCheck.objects.create(
            checked_on=today(),
            actor_id=getattr(actor, "pk", None),
            actor=actor_name(actor),
            result=result,
            loans=equal,
            findings=findings,
        )
        record(actor, "check.done", str(check), new=str(result), note=f"{len(findings)} findings")
    return check


def last_check() -> DailyCheck | None:
    return DailyCheck.objects.first()


def has_problem() -> bool:
    last = last_check()
    return last is not None and last.result == Result.PROBLEM


def checks_done():
    """All of them, the newest first."""
    return DailyCheck.objects.all()


def _is_due() -> bool:
    last = DailyCheck.objects.filter(checked_on=today()).first()
    if last is None:
        return True
    return last.result == Result.UNKNOWN and last.at < timezone.now() - LOOK_AGAIN_AFTER


# --- Every day ---


def daily_work():
    """Safe to run at any time. Not inside a transaction: the check waits for Mifos."""
    if not Loan.objects.exists():
        return
    save_month(today().replace(day=1) - timedelta(days=1))
    if _is_due():
        run_check()


def save_month(day: date):
    """Keep the public figures of the month of this day, once. Later calls change nothing."""
    month = day.replace(day=1)
    if MonthlyFigure.objects.filter(month=month).exists() or not Loan.objects.exists():
        return
    # Nothing was lent in or before that month, so there is nothing to tell about it.
    if not Loan.objects.filter(paid_out_on__lte=day).exists():
        return
    now = figures.public_figures()
    values = {name: getattr(now, name) for name in figures.PUBLIC_FIELDS}
    MonthlyFigure.objects.get_or_create(month=month, defaults=values)


def months():
    """The saved figures, the newest first."""
    return MonthlyFigure.objects.all()


# --- Reset demo ---


def forget_reports():
    """For "Reset demo" only: they are about loans that are gone. The database refuses this delete
    without the switch."""
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL p2p.demo_reset = 'on'")
        DailyCheck.objects.all().delete()
        MonthlyFigure.objects.all().delete()
        cursor.execute("SET LOCAL p2p.demo_reset = 'off'")
