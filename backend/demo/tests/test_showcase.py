"""The two accounts with data: one click, then the helper program plays seven months."""

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from core.exceptions import DomainError
from core.models import AuditLog, DemoJob
from core.services import roles_of
from demo import helpers, people, showcase
from demo import services as tools
from integrations.models import MockPerson
from loans.models import Loan
from los.tests.conftest import App
from recovery.models import WriteOff
from reports.services import last_check

from .conftest import Staff


@pytest.fixture
def admin(db, monkeypatch):
    cast = [person for person in people.demo_people() if person.code in showcase.CAST]
    assert len(cast) == len(showcase.CAST)
    monkeypatch.setattr(tools, "demo_people", lambda: cast)
    tools.load_demo()
    return Staff("admin", "Admin")


def boss():
    return get_user_model().objects.get(username="admin")


def app(code) -> dict:
    """What this person sees in the app, by address."""
    client = App(MockPerson.objects.get(code=code).user, "DEMO-B01").client

    def get(path):
        return client.get(f"/api/{path}").json()

    return {
        "loans": sorted(loan["status"] for loan in get("loans/")["results"]),
        "borrow": {row["status"] for row in get("borrow-requests/")["results"]},
        "lend": {row["status"] for row in get("lend-requests/")["results"]},
        "lent": {loan["status"] for loan in get("lender/portfolio/")["loans"]},
        "lost": get("lender/portfolio/")["totals"]["lost"],
        "to_find": len(get("listings/")["results"]),
        "limit": get("borrow-requests/my-limit/")["limit"]["outcome"],
        "complaints": [row["status"] for row in get("complaints/")["results"]],
        "can_pay": any(row["next"] and row["next"]["can_pay"] for row in get("loans/")["results"]),
        "messages": get("notifications/")["unread"],
    }


def test_two_accounts_show_everything(admin):
    assert "up to 6 minutes" in admin.press("demo-showcase")
    assert "being made already" in admin.press("demo-showcase")
    assert "Waiting for the helper program" in admin.open("demo")
    showcase.work()
    job = DemoJob.objects.get()
    assert (job.status, job.problem) == ("DONE", "")
    assert "Ready since" in admin.open("demo")

    one, two = app(showcase.FIRST), app(showcase.SECOND)
    assert one["loans"] == ["ACTIVE", "CLOSED"]
    assert one["borrow"] == {"PAID_OUT", "SIGNING"}
    assert one["lent"] == {"ACTIVE", "CLOSED", "LATE", "WRITTEN_OFF"}
    assert one["can_pay"]
    assert (one["limit"], one["complaints"]) == ("READY", ["ANSWERED"])
    assert two["loans"] == ["LATE"]
    assert two["borrow"] == {"PAID_OUT", "DECLINED"}
    assert "NEEDS_INFO" in two["lend"]
    assert two["lent"] == {"ACTIVE", "CLOSED", "WRITTEN_OFF"}
    assert (two["limit"], two["complaints"]) == ("NOT_NOW", ["OPEN"])
    for account in (one, two):
        assert float(account["lost"]) > 0
        assert account["to_find"] == 2
        assert account["messages"] > 10

    # Two different people, and the second one is no colleague.
    write_off = WriteOff.objects.get()
    assert (write_off.asked_by, write_off.decided_by.username) == (boss(), showcase.STAFF_NAME)
    assert not write_off.decided_by.is_active
    assert last_check().result == "GOOD"
    assert "Nisha Demo" in admin.open("users", status="submitted")

    assert "Reset the demo first" in admin.press("demo-showcase")
    assert "back at the start" in admin.press("demo-reset")
    assert not Loan.objects.exists()
    first = MockPerson.objects.get(code=showcase.FIRST).user
    assert set(roles_of(first)) == {"Borrower"}
    assert "up to 6 minutes" in admin.press("demo-showcase")  # and once more


def test_other_tools_wait(admin):
    showcase.ask(actor=boss())
    DemoJob.objects.update(status="RUNNING", started_at="2000-01-01T00:00Z")
    tools._not_while_making()  # that one hangs since long ago
    from django.utils import timezone

    DemoJob.objects.update(started_at=timezone.now())
    for name in ("demo-clock", "demo-reset", "demo-maya", "demo-lenders"):
        assert "Wait until they are ready" in admin.press(name)
    with pytest.raises(DomainError):
        helpers.let_lenders_act(actor=boss())
    showcase.end_stopped()  # the program starts again
    job = DemoJob.objects.get()
    assert job.status == "FAILED"
    assert "stopped halfway" in admin.open("demo")
    assert "back at the start" in admin.press("demo-reset")


def test_something_goes_wrong(admin, fail, monkeypatch):
    fail("bank", "late")
    assert "fails on purpose" in admin.press("demo-showcase")
    assert not DemoJob.objects.exists()
    fail("bank", "")
    showcase.ask(actor=boss())
    monkeypatch.setattr(showcase._Story, "play", lambda self: 1 / 0)
    showcase.work()  # does not raise
    showcase.work()  # and nothing is left to do
    assert DemoJob.objects.get().status == "FAILED"
    assert "Something went wrong" in admin.open("demo")


def test_only_an_admin_and_only_in_the_demo(admin, settings):
    finance = Staff("finance", "Finance")
    assert finance.browser.post(reverse("portal:demo-showcase")).status_code == 403
    settings.DEMO_TOOLS = False
    with pytest.raises(DomainError):
        showcase.ask(actor=boss())
    assert not AuditLog.objects.filter(action="demo.showcase").exists()
