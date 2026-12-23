from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse

from integrations import services
from integrations.mifos.interface import ESCROW_DEPOSIT, LENDERS_ESCROW
from integrations.models import OutboxItem

PAGE = reverse("portal:mifos")


@pytest.fixture(autouse=True)
def mock_mode(settings):
    settings.MIFOS_MODE = "mock"
    settings.MIFOS_MOCK_FAILURE = ""


@pytest.fixture
def refused(db, settings):
    """A deposit that Mifos refused, because it was not set up."""
    item = services.queue_escrow_move(
        ESCROW_DEPOSIT,
        account=LENDERS_ESCROW,
        amount=Decimal(100),
        on=date(2026, 12, 23),
        reference="move-1",
    )
    services.send_outbox()
    return item


def test_finance_starts_on_the_mifos_page(staff_client):
    client = staff_client("Finance")
    assert client.get(reverse("portal:home")).url == PAGE
    page = client.get(PAGE).content.decode()
    assert "Connected" in page
    assert "Mock (a stand-in" in page
    assert "Everything has been sent." in page


def test_page_opens_while_mifos_is_down(staff_client, settings):
    settings.MIFOS_MOCK_FAILURE = "no_reply"
    response = staff_client("Finance").get(PAGE)
    assert response.status_code == 200
    assert b"Not connected" in response.content
    assert b"Changes are safe" in response.content


def test_try_again_sends_a_refused_change(staff_client, refused):
    client = staff_client("Finance")
    assert b"Run setup_mifos first" in client.get(PAGE).content
    services.setup_mifos()
    response = client.post(reverse("portal:outbox-retry", args=[refused.pk]), follow=True)
    assert b"back in line" in response.content
    services.send_outbox()
    assert OutboxItem.objects.get().status == "sent"
    response = client.post(reverse("portal:outbox-retry", args=[refused.pk]), follow=True)
    assert b"already been sent" in response.content


def test_other_staff_cannot_try_again(staff_client, refused):
    client = staff_client("Reviewer")
    assert client.post(reverse("portal:outbox-retry", args=[refused.pk])).status_code == 403
    refused.refresh_from_db()
    assert refused.status == "refused"
