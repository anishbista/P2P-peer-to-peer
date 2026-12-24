import pytest

from agreements.models import Agreement
from los.tests.conftest import app, demo, mock_mode, person  # noqa: F401  (shared fixtures)
from market.tests.conftest import LENDERS, lender, listed, pledge  # noqa: F401
from registration.models import OtpRequest


@pytest.fixture
def full(listed, lender):  # noqa: F811
    """Sita's loan with eight lenders: (her app, the lenders' apps, the agreement)."""

    def make(app):  # noqa: F811
        listing = listed()
        lenders = [lender(code) for code in LENDERS[:8]]
        for sender in lenders:
            assert pledge(sender, listing).status_code == 201
        return app("DEMO-B01"), lenders, Agreement.objects.get()

    return make


def read(sender, agreement):
    return sender.get(f"agreements/{agreement.pk}/").json()


def ask_code(sender, agreement):
    return sender.post(f"agreements/{agreement.pk}/code/")


def sign(sender, agreement, **changes):
    """Ask for a code, then sign with it."""
    fingerprint = read(sender, agreement)["fingerprint"]
    OtpRequest.objects.filter(phone=sender.user.username).delete()  # no waiting for a new code
    assert ask_code(sender, agreement).status_code == 200
    data = {"code": "123456", "fingerprint": fingerprint, "has_read": True} | changes
    return sender.post(f"agreements/{agreement.pk}/sign/", data)
