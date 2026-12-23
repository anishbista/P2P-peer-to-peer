"""The platform's date. Ask here, never the computer: the demo clock can move it.

Times (`timezone.now()`) stay real: the audit log and code lifetimes need them.
"""

from datetime import date

from django.utils import timezone

from .models import DemoClock


def today() -> date:
    return moved_to() or timezone.localdate()


def moved_to() -> date | None:
    """The date the demo clock stands on, or None while we follow the calendar."""
    return DemoClock.objects.values_list("date", flat=True).first()


def add_months(start: date, months: int) -> date:
    """The same day of a later month, or its last day when that month is shorter."""
    year, month = divmod(start.month - 1 + months, 12)
    first = date(start.year + year, month + 1, 1)
    following = date(first.year + first.month // 12, first.month % 12 + 1, 1)
    return first.replace(day=min(start.day, (following - first).days))
