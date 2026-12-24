"""Files for a spreadsheet. People are numbers here, as in the audit log: no names, no phones."""

import csv
import json

from django.db.models import Sum

from core.clock import today
from core.exceptions import DomainError, NotAllowed
from core.models import AuditLog
from core.services import may_open, record
from loans import services as loans
from loans.models import Loan
from money import services as money

NOTHING = 0
# A spreadsheet would run a cell that starts like this as a formula.
FORMULA_STARTS = ("=", "+", "-", "@", "\t", "\r", "\n")


def _cell(value) -> str:
    if value is None:
        return ""
    if isinstance(value, dict | list):
        value = json.dumps(value, ensure_ascii=False)
    text = str(value)
    return f"'{text}" if text.startswith(FORMULA_STARTS) else text


def _loans():
    yield (
        "Loan",
        "Borrower",
        "Status",
        "Amount",
        "Yearly rate in percent",
        "Months",
        "Paid out on",
        "Closed on",
        "Loan paid back",
        "Interest paid",
        "Loan still out",
        "Days late",
    )
    found = loans.with_late_days(Loan.objects.order_by("created_at")).annotate(
        repaid=Sum("repayments__principal", filter=loans.ARRIVED),
        interest=Sum("repayments__interest", filter=loans.ARRIVED),
    )
    for loan in found.iterator():
        owed = loan.status in loans.OWED
        yield (
            loan.pk,
            f"User {loan.borrower_id}",
            loan.status,
            loan.amount,
            loan.rate_pct,
            loan.term_months,
            loan.paid_out_on,
            loan.closed_on,
            loan.repaid or NOTHING,
            loan.interest or NOTHING,
            loan.amount - (loan.repaid or NOTHING),
            loans.days_since(loan.late_since) if owed else NOTHING,
        )


def _moves(status: str = ""):
    yield (
        "Transfer",
        "Loan or request",
        "What",
        "Person",
        "Amount",
        "Status",
        "Asked on",
        "Ended on",
    )
    for move in money.moves(status).order_by("created_at").iterator():
        yield (
            move.pk,
            move.request_id,
            move.get_kind_display(),
            f"User {move.person_id}",
            move.amount,
            move.status,
            move.asked_on,
            move.ended_on,
        )


def _audit(until: int):
    yield "Number", "When", "Who", "What", "About", "Old value", "New value", "Note"
    for entry in AuditLog.objects.filter(pk__lte=until).order_by("pk").iterator():
        yield (
            entry.pk,
            entry.at.isoformat(timespec="seconds"),
            entry.actor,
            entry.action,
            entry.target,
            entry.old_value,
            entry.new_value,
            entry.note,
        )


# {what: the page that shows the same, so who may open it may also download it}
PAGES = {"loans": "escrow", "transfers": "escrow", "audit": "audit"}


class _Line:
    """What the csv module writes to. It hands the line back instead of keeping the whole file."""

    def write(self, text: str) -> str:
        return text


def _lines(rows):
    writer = csv.writer(_Line())
    yield "\ufeff"  # tells Excel that the file is UTF-8
    for row in rows:
        yield writer.writerow([_cell(value) for value in row])


def export(what: str, *, actor, status: str = ""):
    """(file name, lines of the file). The audit log keeps who took it."""
    if what not in PAGES:
        raise DomainError("unknown_export", "There is no such file.")
    if not may_open(actor, PAGES[what]):
        raise NotAllowed("role_missing", "Your role may not download this.")
    entry = record(actor, "export.downloaded", what, note=status)
    rows = {
        "loans": _loans,
        "transfers": lambda: _moves(status),
        "audit": lambda: _audit(entry.pk),
    }[what]()
    return f"{what}-{today()}.csv", _lines(rows)
