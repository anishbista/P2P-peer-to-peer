"""Business logic for core. Template views and API views both call these functions."""

from django.conf import settings


def get_health() -> dict:
    return {"status": "ok", "debug": settings.DEBUG}
