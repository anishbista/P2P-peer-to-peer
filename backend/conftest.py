import os
from datetime import date

import pytest
from django.utils import timezone

from core.tests.conftest import staff_client  # noqa: F401  (shared fixtures)
from registration.tests.conftest import private_media, user  # noqa: F401  (shared fixtures)


@pytest.fixture
def fail(db):
    """fail("bureau", "no_reply") makes a mock fail; "" makes it work again."""
    from integrations.models import MockFailure

    def switch(service, failure):
        MockFailure.objects.filter(service=service).delete()
        if failure:
            MockFailure.objects.create(service=service, failure=failure)

    return switch


@pytest.fixture(autouse=True)
def mock_mifos(settings):
    """Also when the settings file of this computer says "live": tests must not touch real books."""
    settings.MIFOS_MODE = "mock"


@pytest.fixture(autouse=True)
def calendar(monkeypatch):
    """The calendar always shows the same day, so no test depends on the day it runs. Another one:
    TEST_TODAY=2027-09-24 uv run pytest ..."""
    day = date.fromisoformat(os.environ.get("TEST_TODAY", "2026-12-24"))
    real = timezone.localdate

    def localdate(value=None, timezone=None):
        return real(value, timezone) if value else day

    monkeypatch.setattr(timezone, "localdate", localdate)
