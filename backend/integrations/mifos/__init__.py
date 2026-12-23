"""The only way to reach Mifos. Changes go through the outbox in `integrations/services.py`."""

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from .interface import MifosClient


def get_client() -> MifosClient:
    if settings.MIFOS_MODE == "live":
        from .live import LiveMifos

        return LiveMifos()
    if settings.MIFOS_MODE == "mock":
        from .mock import MockMifos

        return MockMifos()
    raise ImproperlyConfigured('MIFOS_MODE must be "live" or "mock".')
