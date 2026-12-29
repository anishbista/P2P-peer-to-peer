"""Step 13: the dashboard, the public figures and the downloads."""

import csv
import io
from datetime import timedelta
from decimal import Decimal

import pytest
from django.db import connection
from rest_framework.test import APIClient

from core.clock import today
from core.exceptions import NotAllowed
from core.models import AuditLog, DemoClock
from core.services import record
from market.models import Listing, Pledge
from money.tests.conftest import LENDERS, pay_next, send_to_mifos
from recovery import services as recovery
from recovery.tests.conftest import months
from reports import exports, figures, services
from reports.models import MonthlyFigure

D = Decimal


def sql(query):
    """A direct count in the database, without any of our code."""
    with connection.cursor() as cursor:
        cursor.execute(query)
        return cursor.fetchone()


PAID = """SELECT r.loan_id, sum(r.principal) AS principal FROM money_repayment r
    JOIN money_moneymove m ON m.repayment_id = r.id AND m.status = 'DONE' GROUP BY r.loan_id"""
LEFT = f"""SELECT l.*, l.amount - coalesce(p.principal, 0) AS left_over
    FROM loans_loan l LEFT JOIN ({PAID}) p ON p.loan_id = l.id"""
RUNNING = "status IN ('ACTIVE', 'LATE', 'DEFAULTED')"


def oldest_unpaid(day):
    return f"""SELECT l.id, l.left_over, DATE '{day}' - min(i.due_date) AS days
        FROM ({LEFT}) l JOIN loans_instalment i ON i.loan_id = l.id AND i.due_date < DATE '{day}'
        WHERE l.{RUNNING} AND NOT EXISTS (
            SELECT 1 FROM money_repayment r JOIN money_moneymove m
            ON m.repayment_id = r.id AND m.status = 'DONE' WHERE r.instalment_id = i.id)
        GROUP BY l.id, l.left_over"""


def compare_with_database():
    shown, now = figures.dashboard(), figures.public_figures()
    assert shown.figures == now
    assert (now.loans, now.lent) == sql("SELECT count(*), coalesce(sum(amount), 0) FROM loans_loan")
    assert (now.running, now.still_out) == sql(
        f"SELECT count(*), coalesce(sum(left_over), 0) FROM ({LEFT}) l WHERE {RUNNING}"
    )
    assert (now.written_off_loans, now.lost) == sql(
        f"SELECT count(*), coalesce(sum(left_over), 0) FROM ({LEFT}) l WHERE status = 'WRITTEN_OFF'"
    )
    late = oldest_unpaid(today())
    assert (now.late_loans, now.late_out) == sql(
        f"SELECT count(*), coalesce(sum(left_over), 0) FROM ({late}) x"
    )
    spans = ("days BETWEEN 1 AND 30", "days BETWEEN 31 AND 90", "days > 90")
    for group, span in zip(shown.late, spans, strict=True):
        assert (group.loans, group.left) == sql(
            f"SELECT count(*), coalesce(sum(left_over), 0) FROM ({late}) x WHERE {span}"
        )
    assert now.defaulted_loans == shown.late[-1].loans
    assert (shown.closed,) == sql("SELECT count(*) FROM loans_loan WHERE status = 'CLOSED'")
    assert (shown.repaid,) == sql(f"SELECT coalesce(sum(principal), 0) FROM ({PAID}) p")
    assert (shown.written_off,) == sql("SELECT coalesce(sum(amount), 0) FROM recovery_lossrecord")
    assert shown.recovered == shown.written_off - now.lost
    assert shown.on_time == now.running - now.late_loans
    return shown


def test_without_loans(db):
    shown = compare_with_database()
    assert (shown.on_time_pct, shown.days_to_fill, shown.figures.late_pct) == (None, None, None)


def test_the_dashboard_equals_a_direct_count(running, staff):
    """ "Done when": two loans, through every state."""
    maya, _ = running()
    # Lenders 1 and 3 to 5 have Maya's loan. Sita's is smaller, so the same ones can have both.
    running("DEMO-B01", LENDERS[5:9], amount="100000")
    shown = compare_with_database()
    assert (shown.figures.running, shown.on_time_pct) == (2, D("100.0"))
    states = []
    for _ in range(7):
        months(1)
        shown = compare_with_database()
        states.append([group.loans for group in shown.late])
    assert states[3:] == [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]]
    assert shown.on_time_pct == D("50.0")
    loan = maya.user.loans.get()
    asked = recovery.ask_write_off(loan, reason="Gone", actor=staff())
    recovery.approve_write_off(asked.pk, amount=asked.amount, actor=staff())
    shown = compare_with_database()
    assert shown.figures.lost == D("75925.71")
    pay_next(maya)
    shown = compare_with_database()
    assert shown.recovered == loan.instalments.get(number=4).principal
    for _ in range(5):
        months(1)
    shown = compare_with_database()
    assert (shown.closed, shown.figures.running) == (1, 0)


def test_days_to_find_all_lenders(running):
    running()
    assert figures.dashboard().days_to_fill == 0
    listing = Listing.objects.get()
    with connection.cursor() as cursor:
        cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
    Listing.objects.update(opened_on=today() - timedelta(days=3))
    first = Pledge.objects.filter(listing=listing).first()
    assert first.pledged_on == today()
    shown = figures.dashboard()
    assert (shown.filled, shown.days_to_fill) == (1, D("3.0"))


# --- Month by month ---


def compare_months(count=None):
    shown = figures.by_month(count, figures.public_figures())
    for month in shown:
        inside = f"date_trunc('month', {{}}) = DATE '{month.first}'"
        assert (month.loans, month.lent) == sql(
            "SELECT count(*), coalesce(sum(amount), 0) FROM loans_loan WHERE "
            + inside.format("paid_out_on")
        )
        assert (month.repaid, month.interest) == sql(
            """SELECT coalesce(sum(r.principal), 0), coalesce(sum(r.interest), 0)
            FROM money_repayment r JOIN money_moneymove m ON m.repayment_id = r.id
            WHERE m.status = 'DONE' AND """
            + inside.format("m.ended_on")
        )
    return shown


def test_months_without_loans(db):
    (only,) = compare_months()
    assert only.first == today().replace(day=1)
    assert (only.loans, only.lent, only.repaid, only.late_pct) == (0, 0, 0, None)
    assert len(compare_months(12)) == 12


def test_months_equal_a_direct_count(running):
    running()
    start = today().replace(day=1)
    months(5)
    running("DEMO-B01", LENDERS[5:9], amount="100000")
    everything = compare_months()
    assert everything[0].first == services.Loan.objects.earliest("paid_out_on").paid_out_on.replace(
        day=1
    )
    assert everything[0].first <= start
    assert sum(month.lent for month in everything) == 200000
    assert sum(month.repaid for month in everything) == figures.dashboard().repaid
    # Each month as it was saved, and this month as it is now.
    saved = {row.month: row.late_pct for row in MonthlyFigure.objects.all()}
    assert [m.late_pct for m in everything[:-1]] == [saved[m.first] for m in everything[:-1]]
    assert everything[-1].late_pct == figures.public_figures().late_pct
    # A shorter time is the end of the longer one.
    assert compare_months(3) == everything[-3:]
    longer = compare_months(12)
    assert longer[-len(everything) :] == everything
    assert [month.first.day for month in longer] == [1] * 12


def test_loans_of_a_month(running):
    running()
    loan = services.Loan.objects.get()
    assert list(figures.paid_out_in(loan.paid_out_on)) == [loan]
    assert not figures.paid_out_in(loan.paid_out_on - timedelta(days=40))


# --- Public figures ---


def test_everyone_may_see_the_public_figures(defaulted):
    maya, _, _ = defaulted()
    answer = APIClient().get("/api/platform-figures/")  # not signed in
    assert answer.status_code == 200
    now = answer.json()["now"]
    assert now["lent"] == "100000.00"
    assert (now["late_loans"], now["defaulted_loans"], now["late_pct"]) == (1, 1, "100.0")
    assert now["late_out"] == "75925.71"
    assert (now["lost"], now["lost_pct"]) == ("0.00", "0.0")
    assert answer.json()["default_after_days"] == 90
    text = answer.content.decode()
    for private in ("Maya", maya.user.username, str(maya.user.loans.get().pk)):
        assert private not in text


def test_each_month_is_kept_as_it_was(running):
    running()
    start = today()
    months(5)
    saved = list(MonthlyFigure.objects.order_by("month"))
    assert [row.month for row in saved] == [
        services.Loan.objects.get().paid_out_on.replace(day=1),
        *(row.month for row in saved[1:]),
    ]
    assert len(saved) == 5
    assert saved[0].as_of == start
    assert (saved[0].still_out, saved[0].late_loans) == (100000, 0)
    assert all(row.month.month == row.as_of.month for row in saved)
    # Now it is late, and what is saved for the months before does not change.
    months(1)
    latest = MonthlyFigure.objects.first()
    assert (latest.late_loans, latest.late_pct) == (1, D("100.0"))
    before = MonthlyFigure.objects.count()
    services.daily_work()
    assert MonthlyFigure.objects.count() == before
    shown = APIClient().get("/api/platform-figures/").json()["months"]
    assert [row["month"] for row in shown] == sorted((row["month"] for row in shown), reverse=True)


def test_a_new_month_without_the_demo_clock(running):
    running()
    paid_out = services.Loan.objects.get().paid_out_on
    DemoClock.objects.create(date=(paid_out.replace(day=1) + timedelta(days=32)).replace(day=1))
    send_to_mifos()
    services.daily_work()
    assert MonthlyFigure.objects.get().month == paid_out.replace(day=1)


# --- Downloads ---


def read(what, actor, status=""):
    name, lines = exports.export(what, actor=actor, status=status)
    text = "".join(lines)
    assert text.startswith("\ufeff")
    return name, list(csv.DictReader(io.StringIO(text[1:])))


def test_downloads(running, staff):
    maya, lenders = running()
    pay_next(maya)
    finance, auditor = staff("Finance"), staff("Auditor")
    name, (loan,) = read("loans", finance)
    assert name == f"loans-{today()}.csv"
    assert (loan["Borrower"], loan["Amount"]) == (f"User {maya.user.pk}", "100000.00")
    assert (loan["Loan paid back"], loan["Interest paid"]) == ("7958.26", "833.33")
    assert (loan["Loan still out"], loan["Days late"]) == ("92041.74", "0")
    _, moves = read("transfers", finance)
    assert len(moves) == 1 + 4 + 1 + 1 + 4  # fee, shares, payout, repayment, paybacks
    assert read("transfers", finance, status="FAILED")[1] == []
    _, lines = read("audit", auditor)
    assert len(lines) == AuditLog.objects.count()
    assert lines[-1]["What"] == "export.downloaded"  # its own line is the last
    everything = str(moves) + str(loan) + str(lines)
    for user in (maya.user, *(sender.user for sender in lenders)):
        assert user.username not in everything
        assert user.registration.personal.first_name not in str(moves) + str(loan)
    downloads = AuditLog.objects.filter(action="export.downloaded")
    assert downloads.count() == 4


@pytest.mark.parametrize(
    ("what", "allowed"),
    [
        ("loans", {"Finance", "Admin"}),
        ("transfers", {"Finance", "Admin"}),
        ("audit", {"Auditor", "Admin"}),
    ],
)
def test_who_may_download(what, allowed, staff, db):
    for role in ("Reviewer", "Finance", "Auditor", "Admin"):
        if role in allowed:
            exports.export(what, actor=staff(role))
        else:
            with pytest.raises(NotAllowed):
                exports.export(what, actor=staff(role))


def test_a_cell_never_runs_as_a_formula(staff, db):
    record(None, "test.formula", "=1+1", new={"a": "é"}, note='@SUM("x")')
    _, lines = read("audit", staff("Auditor"))
    line = next(line for line in lines if line["What"] == "test.formula")
    assert line["About"] == "'=1+1"
    assert line["Note"] == '\'@SUM("x")'
    assert line["New value"] == '{"a": "é"}'
