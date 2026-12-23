from datetime import timedelta

import pytest
from django.utils import timezone

from integrations.models import OutboxItem


@pytest.fixture(autouse=True)
def mock_mode(settings):
    """These tests never need a running Mifos, whatever the environment says."""
    settings.MIFOS_MODE = "mock"
    settings.MIFOS_MOCK_FAILURE = ""


@pytest.fixture
def pause_is_over():
    """Moves every waiting item to "due now", as if time had passed."""

    def skip():
        OutboxItem.objects.update(next_try_at=timezone.now() - timedelta(seconds=1))

    return skip
