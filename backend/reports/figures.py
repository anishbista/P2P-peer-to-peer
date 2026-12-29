"""Numbers about all loans together, counted from the records each time. Only reads."""

from dataclasses import dataclass, fields
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Count, Max, Q, Sum
from django.db.models.functions import TruncMonth

from core.clock import today
from loans import services as loans
from loans.models import Loan
from market.models import Listing, Pledge
from money.models import Repayment
from recovery import services as recovery

from .models import MonthlyFigure, Percentages, share_of

NOTHING = Decimal(0)


@dataclass(frozen=True)
class _Row:
    """What counts of one loan."""

    status: str
    amount: Decimal
    left: Decimal  # of the money lent
    days_late: int


def _rows() -> list[_Row]:
    found = loans.with_late_days(Loan.objects.all()).annotate(
        repaid=Sum("repayments__principal", filter=loans.ARRIVED)
    )
    return [
        _Row(
            loan.status,
            loan.amount,
            loan.amount - (loan.repaid or NOTHING),
            loans.days_since(loan.late_since) if loan.status in loans.RUNNING else 0,
        )
        for loan in found
    ]


def _sum(amounts) -> Decimal:
    return sum(amounts, NOTHING)


@dataclass(frozen=True)
class PublicFigures(Percentages):
    """Safe for everyone to see: no person, no single loan."""

    as_of: date
    loans: int  # ever paid out
    lent: Decimal
    running: int
    still_out: Decimal  # of the money lent in running loans
    late_loans: int  # running, with an instalment that is late
    late_out: Decimal  # all the money still out in those
    defaulted_loans: int  # the part of `late_loans` that is late for the longest
    written_off_loans: int
    lost: Decimal  # written off, and not paid back since


PUBLIC_FIELDS = [field.name for field in fields(PublicFigures)]


def _public(rows: list[_Row]) -> PublicFigures:
    running = [row for row in rows if row.status in loans.RUNNING]
    late = [row for row in running if row.days_late]
    longest = recovery.day_ranges()[-1]
    written_off = [row for row in rows if row.status == Loan.Status.WRITTEN_OFF]
    return PublicFigures(
        as_of=today(),
        loans=len(rows),
        lent=_sum(row.amount for row in rows),
        running=len(running),
        still_out=_sum(row.left for row in running),
        late_loans=len(late),
        late_out=_sum(row.left for row in late),
        defaulted_loans=sum(row.days_late in longest for row in late),
        written_off_loans=len(written_off),
        lost=_sum(row.left for row in written_off),
    )


def public_figures() -> PublicFigures:
    return _public(_rows())


@dataclass(frozen=True)
class LateGroup:
    key: str
    label: str
    loans: int
    left: Decimal


@dataclass(frozen=True)
class Dashboard:
    figures: PublicFigures
    closed: int
    repaid: Decimal  # of the money lent, in all loans
    on_time: int  # running loans with nothing late
    on_time_pct: Decimal | None
    late: list[LateGroup]
    written_off: Decimal  # on the days it was given up
    recovered: Decimal  # and the part of that which came back since
    filled: int  # loans that found all their lenders
    days_to_fill: Decimal | None  # on average


def _days_to_fill() -> list[int]:
    """From the day lenders could see a loan to its last pledge, for each loan that was full."""
    filled = Listing.objects.filter(request__agreement__isnull=False).annotate(
        full_on=Max("pledges__pledged_on", filter=~Q(pledges__status=Pledge.Status.CANCELLED))
    )
    return [(item.full_on - item.opened_on).days for item in filled if item.full_on]


def dashboard() -> Dashboard:
    rows = _rows()
    figures = _public(rows)
    late = [row for row in rows if row.days_late]
    on_time, days = figures.running - len(late), _days_to_fill()
    written_off = recovery.total_written_off()
    average = Decimal(sum(days)) / len(days) if days else None
    return Dashboard(
        figures=figures,
        closed=sum(row.status == Loan.Status.CLOSED for row in rows),
        repaid=_sum(row.amount - row.left for row in rows),
        on_time=on_time,
        on_time_pct=share_of(on_time, figures.running),
        late=[
            LateGroup(
                span.key,
                span.label,
                sum(row.days_late in span for row in late),
                _sum(row.left for row in late if row.days_late in span),
            )
            for span in recovery.day_ranges()
        ],
        written_off=written_off,
        recovered=written_off - figures.lost,
        filled=len(days),
        days_to_fill=average and average.quantize(Decimal("0.1"), ROUND_HALF_UP),
    )


# --- Month by month, for the charts of staff ---


@dataclass(frozen=True)
class Month:
    first: date
    loans: int  # paid out in it
    lent: Decimal
    repaid: Decimal  # of the money lent, on the day it arrived
    interest: Decimal
    # At its end; for this month: now. None: no money was out, or nothing was saved.
    late_pct: Decimal | None


def _month_before(first: date) -> date:
    return (first - timedelta(days=1)).replace(day=1)


def _last_months(count: int | None) -> list[date]:
    """The first day of each, the oldest first. None: since the first loan."""
    month = today().replace(day=1)
    if count is None:
        oldest = Loan.objects.order_by("paid_out_on").values_list("paid_out_on", flat=True).first()
        start = min(oldest.replace(day=1), month) if oldest else month
    found = [month]
    while len(found) < count if count else found[-1] > start:
        found.append(_month_before(found[-1]))
    return found[::-1]


def by_month(count: int | None, now: PublicFigures) -> list[Month]:
    """The last `count` months with this one, or all since the first loan."""
    months = _last_months(count)
    lent = {
        row["month"]: row
        for row in Loan.objects.filter(paid_out_on__gte=months[0])
        .annotate(month=TruncMonth("paid_out_on"))
        .values("month")
        .annotate(loans=Count("pk"), total=Sum("amount"))
        .order_by()
    }
    back = {
        row["month"]: row
        for row in Repayment.objects.filter(move__status="DONE", move__ended_on__gte=months[0])
        .annotate(month=TruncMonth("move__ended_on"))
        .values("month")
        .annotate(lent=Sum("principal"), extra=Sum("interest"))
        .order_by()
    }
    late = {row.month: row.late_pct for row in MonthlyFigure.objects.filter(month__gte=months[0])}
    late[months[-1]] = now.late_pct
    return [
        Month(
            first=month,
            loans=lent[month]["loans"] if month in lent else 0,
            lent=lent[month]["total"] if month in lent else NOTHING,
            repaid=back[month]["lent"] if month in back else NOTHING,
            interest=back[month]["extra"] if month in back else NOTHING,
            late_pct=late.get(month),
        )
        for month in months
    ]


def paid_out_in(month: date):
    """The loans that started in this month, the newest first."""
    return (
        Loan.objects.filter(paid_out_on__year=month.year, paid_out_on__month=month.month)
        .select_related("borrower__registration__personal")
        .order_by("-paid_out_on", "-created_at")
    )
