"""Stand-ins for outside services (SMS, OCR, liveness). Replace each function with a real provider.

Every function refuses to run unless settings.REGISTRATION_USE_MOCKS is on.
"""

from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings

from integrations import services as integrations

from .exceptions import ProviderUnavailable


def _require_mocks():
    if not settings.REGISTRATION_USE_MOCKS:
        raise ProviderUnavailable()


def send_otp(phone: str, lifetime: timedelta):
    """Send a code to the phone. Returns the code and how long it works."""
    _require_mocks()
    return integrations.send_code(phone, lifetime)


def extract_nid(front_image, personal) -> dict:
    """Mock OCR: echoes the user's personal details and fills the rest with sample data."""
    _require_mocks()
    return {
        "nid_number": integrations.read_id_number(personal.application.user),
        "full_name": personal.full_name,
        "full_name_ne": "नमुना नाम",
        "date_of_birth": personal.date_of_birth,
        "gender": personal.gender,
        "citizenship_number": "27-01-75-01234",
        "permanent_address": f"{personal.municipality}-{personal.ward}, {personal.district}",
        "father_name": "Sample Father",
        "mother_name": "Sample Mother",
    }


def check_liveness(selfie, nid_front_image) -> bool:
    """Mock liveness and face match: always passes."""
    _require_mocks()
    return True


def extract_tds(image, income, today: date) -> dict:
    """Mock OCR: derives plausible figures from the income step."""
    _require_mocks()
    gross = income.monthly_income * 12
    return {
        "fiscal_year": last_fiscal_year(today),
        "employer": income.organization or "Sample Employer Pvt. Ltd.",
        "pan": income.pan or "123456789",
        "gross_income": gross,
        "tax_deducted": (gross * Decimal("0.05")).quantize(Decimal("0.01")),
    }


def last_fiscal_year(today: date) -> str:
    """Last completed Nepali fiscal year (BS), e.g. '2082/83'. A new one starts mid-July."""
    current_start = today.year + (57 if (today.month, today.day) >= (7, 17) else 56)
    return f"{current_start - 1}/{current_start % 100:02d}"
