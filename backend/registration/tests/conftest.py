from datetime import date
from decimal import Decimal
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from rest_framework.serializers import ImageField

from registration import services


@pytest.fixture(autouse=True)
def private_media(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    # Fast hashing keeps the OTP tests quick.
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
    return tmp_path


def image_file(fmt="PNG"):
    buffer = BytesIO()
    Image.new("RGB", (4, 4)).save(buffer, fmt)
    return SimpleUploadedFile(f"photo.{fmt.lower()}", buffer.getvalue(), f"image/{fmt.lower()}")


def checked_image(fmt="PNG"):
    """An upload as the services receive it: already parsed by the API's ImageField."""
    return ImageField().to_internal_value(image_file(fmt))


PERSONAL = {
    "first_name": "Sita",
    "middle_name": "",
    "last_name": "Rai",
    "date_of_birth": date(1995, 5, 1),
    "gender": "female",
    "email": "",
    "province": "bagmati",
    "district": "Kathmandu",
    "municipality": "Kathmandu",
    "ward": 10,
}
NID = {
    "nid_number": "123-456-789-0",
    "full_name": "Sita Rai",
    "full_name_ne": "सीता राई",
    "date_of_birth": date(1995, 5, 1),
    "gender": "female",
    "citizenship_number": "27-01-75-01234",
    "permanent_address": "Kathmandu-10",
    "father_name": "Father Rai",
    "mother_name": "Mother Rai",
}
INCOME = {
    "source": "salary",
    "organization": "Acme Nepal",
    "designation": "Engineer",
    "employment_type": "permanent",
    "years_of_service": 3,
    "monthly_income": Decimal("80000.00"),
    "other_income": None,
    "pan": "301234567",
}
TDS = {
    "fiscal_year": "2082/83",
    "employer": "Acme Nepal",
    "pan": "301234567",
    "gross_income": Decimal("960000.00"),
    "tax_deducted": Decimal("48000.00"),
}


@pytest.fixture
def user(db):
    services.request_otp(phone="9812345678", terms_accepted=True)
    _, application = services.verify_otp(phone="9812345678", code="123456")
    return application.user


def advance(user, to):
    """Complete every step before `to`."""
    actions = {
        "personal": lambda: services.save_personal(user, **PERSONAL),
        "nid_upload": lambda: services.upload_nid(user, front_image=checked_image()),
        "nid_confirm": lambda: services.confirm_nid(user, consent=True, **NID),
        "face": lambda: services.verify_face(user, selfie=checked_image()),
        "income": lambda: services.save_income(user, **INCOME),
        "tds": lambda: services.skip_tds(user),
        "review": lambda: services.submit(user, declaration_accepted=True),
    }
    for step in services.STEPS[: services.STEPS.index(to)]:
        actions[step]()
