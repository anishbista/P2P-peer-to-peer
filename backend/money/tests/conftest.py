import pytest
from django.utils import timezone

from agreements.models import Agreement
from agreements.tests.conftest import sign
from integrations.models import OutboxItem
from los.tests.conftest import app, demo, mock_mode, person  # noqa: F401  (shared fixtures)
from market.models import Listing
from market.services import left_of
from market.tests.conftest import LENDERS, lender, listed, pledge  # noqa: F401
from money import services
from payment_accounts import services as payment_accounts

MAYA = "DEMO-B06"  # her loan of 100,000 needs four lenders


@pytest.fixture
def signed(app, listed, lender, monkeypatch):  # noqa: F811
    """signed(borrower, lenders) gives their apps, after everyone has signed."""
    # These tests are not about the file, and making it is the slowest part.
    monkeypatch.setattr("agreements.services.make_pdf", lambda terms: b"%PDF- a small one")

    def make(borrower=MAYA, lenders=LENDERS[:1] + LENDERS[2:5], **changes):
        listing = listed(borrower, **changes)
        senders = [lender(code) for code in lenders]
        for sender in senders:
            left = left_of(Listing.objects.get(pk=listing.pk))
            assert pledge(sender, listing, str(min(left, 25000))).status_code == 201
        if not listing.request.fee:
            add_account(app(borrower))  # nothing to pay, so it is needed to sign
        agreement = Agreement.objects.get(request=listing.request)
        for sender in [app(borrower), *senders]:
            assert sign(sender, agreement).status_code == 200
        return app(borrower), senders

    return make


def my_loan(borrower):
    return borrower.get("borrow-requests/").json()["results"][0]


def my_pledge(sender):
    return sender.get("pledges/").json()["results"][0]


def add_account(sender):
    """As the app asks for it before the first payment."""
    if payment_accounts.account_of(sender.user) is None:
        data = {"provider": "nmb", "number": f"{sender.user.pk:014d}", "consent": True}
        assert sender.post("payment-account/", data).status_code == 200


def pay_fee(borrower):
    add_account(borrower)
    response = borrower.post(f"borrow-requests/{my_loan(borrower)['id']}/pay-fee/")
    services.work()  # after the answer, as on a real server
    return response


def send(sender):
    add_account(sender)
    response = sender.post(f"pledges/{my_pledge(sender)['id']}/pay/")
    services.work()
    return response


@pytest.fixture
def paid(signed):
    """The same, after the borrower paid the fee."""

    def make(*args, **kwargs):
        borrower, senders = signed(*args, **kwargs)
        assert pay_fee(borrower).status_code == 200
        for sender in senders:
            add_account(sender)
        return borrower, senders

    return make


def send_to_mifos():
    from integrations.services import send_outbox

    OutboxItem.objects.update(next_try_at=timezone.now())
    send_outbox()


@pytest.fixture
def running(paid):
    """The same, after everyone has sent: the loan runs, and its payment table is here."""

    def make(*args, **kwargs):
        borrower, senders = paid(*args, **kwargs)
        for sender in senders:
            send(sender)
        send_to_mifos()
        services.daily_work()
        return borrower, senders

    return make


def the_loan(borrower):
    return borrower.get("loans/").json()["results"][0]


def pay_next(borrower):
    """Press "Pay now" for the next instalment."""
    loan = the_loan(borrower)
    response = borrower.post(f"loans/{loan['id']}/pay/", {"number": loan["next"]["number"]})
    services.work()
    return response
