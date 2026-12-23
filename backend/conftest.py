import pytest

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
