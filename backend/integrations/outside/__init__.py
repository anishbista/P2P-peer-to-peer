"""The only way to reach an outside service. Checks of a person go through `integrations.services`,
which insists on a consent."""

from django.conf import settings

from .interface import Service, ServiceUnavailable


def get_service(service: Service):
    if settings.OUTSIDE_MODE != "mock":  # no live versions exist yet
        raise ServiceUnavailable()
    from .mocks import MOCKS

    return MOCKS[service]()
