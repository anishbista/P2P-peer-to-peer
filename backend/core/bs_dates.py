"""Bikram Sambat (BS), the calendar of Nepal. The month lengths are those of the app."""

import json
from dataclasses import dataclass
from datetime import date
from functools import cache

from django.conf import settings

FILE = settings.BASE_DIR.parent / "seed" / "bs_calendar.json"
AD_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
AD_NE = [
    "जनवरी",
    "फेब्रुअरी",
    "मार्च",
    "अप्रिल",
    "मे",
    "जुन",
    "जुलाई",
    "अगस्ट",
    "सेप्टेम्बर",
    "अक्टोबर",
    "नोभेम्बर",
    "डिसेम्बर",
]
NEPALI_DIGITS = str.maketrans("0123456789", "०१२३४५६७८९")


@dataclass(frozen=True)
class Calendar:
    first_day: date
    days_in_months: dict[int, list[int]]
    months_en: list[str]
    months_ne: list[str]


@cache
def calendar() -> Calendar:
    data = json.loads(FILE.read_text())
    return Calendar(
        first_day=date.fromisoformat(data["first_day_ad"]),
        days_in_months={int(year): days for year, days in data["days_in_months"].items()},
        months_en=data["months_en"],
        months_ne=data["months_ne"],
    )


def to_bs(day: date) -> tuple[int, int, int]:
    """(year, month, day). Raises ValueError outside the years we know."""
    left = (day - calendar().first_day).days
    if left >= 0:
        for year, months in calendar().days_in_months.items():
            for month, days in enumerate(months, start=1):
                if left < days:
                    return year, month, left + 1
                left -= days
    raise ValueError(f"No BS date is known for {day}.")


def both_dates(day: date, language: str = "en") -> str:
    """As in the app: "23 Dec 2026 (8 Poush 2083 BS)" or "८ पौष २०८३ (२३ डिसेम्बर २०२६)"."""
    year, month, number = to_bs(day)
    if language == "ne":
        ad = f"{day.day} {AD_NE[day.month - 1]} {day.year}"
        return nepali_digits(f"{number} {calendar().months_ne[month - 1]} {year} ({ad})")
    ad = f"{day.day} {AD_EN[day.month - 1]} {day.year}"
    return f"{ad} ({number} {calendar().months_en[month - 1]} {year} BS)"


def nepali_digits(value) -> str:
    return str(value).translate(NEPALI_DIGITS)
