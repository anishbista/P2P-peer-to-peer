import pytest

from los.tests.conftest import App, app, demo, mock_mode, person  # noqa: F401  (shared fixtures)
from market.models import Listing

LENDERS = [f"DEMO-L{number:02d}" for number in (1, 4, 6, 7, 8, 9, 10, 11, 12)]


@pytest.fixture
def listed(app):  # noqa: F811
    """listed("DEMO-B01") sends what Sita asks for, and gives her listing."""

    def send(code="DEMO-B01", **changes):
        answer = app(code).borrow(**changes).json()
        assert answer["status"] == "LISTED", answer
        return Listing.objects.get(request=answer["id"])

    return send


@pytest.fixture
def lender(app):  # noqa: F811
    """lender("DEMO-L01") is the app of Prakash, with an open lend request."""

    def make(code="DEMO-L01", **changes):
        sender = app(code)
        assert sender.lend(**changes).json()["status"] == "OPEN"
        return sender

    return make


def pledge(sender, listing, amount="25000", **changes):
    data = {"amount": amount, "accepts_risk": True} | changes
    return sender.post(f"listings/{listing.pk}/pledges/", data)
