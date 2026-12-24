import pytest
from django.urls import reverse

from complaints.models import Complaint
from core.models import AuditLog
from los.tests.conftest import app, demo, mock_mode, person  # noqa: F401  (shared fixtures)
from market.tests.conftest import lender, listed  # noqa: F401
from money.models import LenderShare
from money.tests.conftest import paid, running, signed  # noqa: F401
from recovery.tests.conftest import staff  # noqa: F401
from reports.tests.conftest import wrong_number  # noqa: F401


def text(response, code=200):
    assert response.status_code == code
    return b"".join(
        response.streaming_content if response.streaming else [response.content]
    ).decode()


@pytest.fixture
def as_(client, staff):  # noqa: F811
    """as_("Finance") is a browser signed in as a new staff member with that role."""

    def sign_in(role):
        client.force_login(staff(role))
        return client

    return sign_in


def page(name, *args):
    return reverse(f"portal:{name}", args=args)


def test_who_may_open_what(as_):
    allowed = {
        "dashboard": {"Reviewer", "Finance", "Admin"},
        "check": {"Finance", "Admin"},
        "complaints": {"Reviewer", "Finance", "Admin"},
    }
    for role in ("Reviewer", "Finance", "Auditor", "Admin"):
        browser = as_(role)
        for name, roles in allowed.items():
            assert browser.get(page(name)).status_code == (200 if role in roles else 403)
        code = 302 if role in allowed["check"] else 403
        assert browser.post(page("check-run")).status_code == code


def test_the_dashboard_is_the_first_page(as_):
    assert as_("Reviewer").get(page("home")).url == page("dashboard")
    assert as_("Auditor").get(page("home")).url == page("audit")
    assert "No loans yet" in text(as_("Reviewer").get(page("dashboard")))


def test_the_dashboard(running, as_):  # noqa: F811
    running()
    shown = text(as_("Reviewer").get(page("dashboard")))
    assert "NPR 100,000.00" in shown
    assert "100.0%" in shown
    assert "Download" not in shown
    shown = text(as_("Finance").get(page("dashboard")))
    assert "Not done yet" in shown
    assert "Download all loans" in shown


def test_the_daily_check(running, as_, wrong_number):  # noqa: F811
    running()
    finance = as_("Finance")
    assert "No check was done yet" in text(finance.get(page("check")))
    shown = text(finance.post(page("check-run"), follow=True))
    assert "1 loan is the same here and in Mifos" in shown
    assert "All good" in shown
    share = LenderShare.objects.first()
    wrong_number(share, amount=share.amount + 1)
    shown = text(finance.post(page("check-run"), follow=True))
    assert "Problem found" in shown
    assert "the shares add up to NPR 100,001, not 100,000" in shown
    assert "Problem found" in text(finance.get(page("dashboard")))


def test_downloads(running, as_):  # noqa: F811
    running()
    finance = as_("Finance")
    response = finance.post(page("export", "loans"))
    assert response["Content-Disposition"].startswith('attachment; filename="loans-')
    assert "100000.00" in text(response)
    assert "Lender's share" in text(finance.post(page("export", "transfers"), {"status": "DONE"}))
    assert finance.post(page("export", "audit")).status_code == 403
    assert finance.post(page("export", "people")).status_code == 404
    assert finance.get(page("export", "loans")).status_code == 405
    assert "export.downloaded" in text(as_("Auditor").post(page("export", "audit")))
    assert "Download the whole log" in text(as_("Auditor").get(page("audit")))
    assert AuditLog.objects.filter(action="export.downloaded").count() == 3


def test_downloading_needs_a_staff_login(client, db):
    response = client.post(page("export", "loans"))
    assert response.status_code == 302
    assert "login" in response.url


def test_answering_a_complaint(app, as_):  # noqa: F811
    sent = {"topic": "PAYMENT", "text": "<b>Where</b> is my money?"}
    assert app("DEMO-B01").post("complaints/", sent).status_code == 201
    complaint = Complaint.objects.get()
    browser = as_("Reviewer")
    assert "Sita Demo" in text(browser.get(page("complaints")))
    shown = text(browser.get(page("complaint", complaint.pk)))
    assert "&lt;b&gt;Where&lt;/b&gt;" in shown  # never as HTML
    answer = page("complaint-answer", complaint.pk)
    assert "Type an answer." in text(browser.post(answer, {"text": " "}, follow=True))
    assert "Answered. The user" in text(browser.post(answer, {"text": "Here."}, follow=True))
    assert "Sita Demo" not in text(browser.get(page("complaints")))
    assert "Sita Demo" in text(browser.get(page("complaints"), {"status": "ANSWERED"}))
    assert "Here." in text(browser.get(page("complaint", complaint.pk)))
    unknown = page("complaint", "00000000-0000-0000-0000-000000000000")
    assert browser.get(unknown).status_code == 404
