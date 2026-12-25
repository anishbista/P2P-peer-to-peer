import pytest
from django.urls import reverse

from core.models import AuditLog
from los.tests.conftest import app, demo, mock_mode, person  # noqa: F401  (shared fixtures)
from market.tests.conftest import lender, listed  # noqa: F401
from money import services
from money.models import MoneyMove
from money.tests.conftest import paid, send, send_to_mifos, signed  # noqa: F401

PAGE = reverse("portal:escrow")


@pytest.fixture
def finance(staff_client):
    return staff_client("Finance")


def text(response):
    assert response.status_code == 200
    return response.content.decode()


def test_only_finance_and_admins(client, staff_client, db):
    assert client.get(PAGE).status_code == 302
    assert staff_client("Reviewer").get(PAGE).status_code == 403


def test_balances_and_transfers(paid, finance, fail):  # noqa: F811
    _, lenders = paid()
    for sender in lenders[:2]:
        send(sender)
    page = text(finance.get(PAGE))
    assert "NPR 50,000.00" in page
    assert "2 on the way to Mifos" in page
    assert "Maya Demo" in page
    assert "Prakash Demo" in page
    send_to_mifos()
    assert text(finance.get(PAGE)).count(">Equal<") == 2
    assert "Prakash Demo" not in text(finance.get(PAGE, {"status": "FAILED"}))
    fail("mifos", "no_reply")
    assert "set to not reply" in text(finance.get(PAGE))


def test_a_refund_that_failed(paid, finance, fail):  # noqa: F811
    paid(amount="25000", lenders=["DEMO-L01"])
    MoneyMove.objects.filter(status="DUE").update(status="ASKED")
    services._hand_over()
    fail("bank", "failed")
    services.work()
    page = text(finance.get(PAGE))
    assert "Money that did not reach its person" in page
    failed = MoneyMove.objects.get(kind="REFUND")
    retry = reverse("portal:escrow-retry", args=[failed.pk])
    assert retry in page
    fail("bank", "")
    assert "The bank was asked again" in text(finance.post(retry, follow=True))
    fee = MoneyMove.objects.get(kind="FEE_REFUND", status="FAILED")  # it went the same way
    finance.post(reverse("portal:escrow-retry", args=[fee.pk]))
    services.work()
    page = text(finance.get(PAGE))
    assert "Money that did not reach its person" not in page
    assert services.balance() == 0
    assert AuditLog.objects.filter(action="money.retried").count() == 2
    assert "does not need a new try" in text(finance.post(retry, follow=True))
