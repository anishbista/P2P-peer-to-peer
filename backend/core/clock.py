"""The platform's date. Ask here, never the computer: step 4 adds a demo clock that moves it."""

from datetime import date

from django.utils import timezone


def today() -> date:
    return timezone.localdate()
