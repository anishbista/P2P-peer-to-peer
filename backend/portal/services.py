"""Admin portal: manage registered users. See docs/SPEC.md, "Feature: Admin portal".

Approving and rejecting live in registration/services.py with the other status changes.
"""

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework.authtoken.models import Token

from registration import services as registration
from registration.exceptions import RegistrationError
from registration.models import (
    Application,
    IncomeDetail,
    NidDocument,
    OtpRequest,
    PersonalDetail,
    TdsCertificate,
)

# Section name -> (model, the same check the mobile app's step uses)
SECTIONS = {
    "personal": (PersonalDetail, registration.check_personal),
    "nid": (NidDocument, registration.check_nid),
    "income": (IncomeDetail, registration.check_income),
    "tds": (TdsCertificate, registration.check_tds),
}
# These hold data read from a photo that only the user can upload.
NEEDS_PHOTO = {"nid", "tds"}
PHOTOS = {"nid": "front_image", "face": "selfie", "tds": "image"}


def list_users(*, search: str = "", status: str = ""):
    users = Application.objects.select_related("user", "personal").order_by("-created_at", "-pk")
    if status:
        users = users.filter(status=status)
    for word in search.split():
        users = users.filter(
            Q(user__username__icontains=word)
            | Q(personal__first_name__icontains=word)
            | Q(personal__middle_name__icontains=word)
            | Q(personal__last_name__icontains=word)
            | Q(nid__nid_number__icontains=word)
        )
    return users


def count_by_status() -> dict[str, int]:
    counts = dict(Application.objects.values_list("status").annotate(Count("pk")))
    return {status: counts.get(status, 0) for status in Application.Status.values}


def get_user(pk: int) -> Application | None:
    return (
        Application.objects.select_related(
            "user", "personal", "nid", "face", "income", "tds", "reviewed_by"
        )
        .filter(pk=pk)
        .first()
    )


def get_photo(application: Application, kind: str):
    record = getattr(application, kind, None)
    return getattr(record, PHOTOS[kind]) if record is not None else None


def _free_phone(raw: str, *, except_user=None) -> str:
    phone = registration.normalize_phone(raw)
    taken = get_user_model().objects.filter(username=phone)
    if except_user is not None:
        taken = taken.exclude(pk=except_user.pk)
    if taken.exists():
        raise RegistrationError("phone_taken", "Another user already has this mobile number.")
    return phone


@transaction.atomic
def create_user(*, phone: str, **personal) -> Application:
    phone = _free_phone(phone)
    registration.check_personal(personal)
    user = get_user_model().objects.create_user(username=phone)  # no password until approved
    application = Application.objects.create(user=user)
    PersonalDetail.objects.create(application=application, **personal)
    return application


@transaction.atomic
def change_phone(application: Application, *, phone: str):
    user = application.user
    user.username = _free_phone(phone, except_user=user)
    user.save(update_fields=["username"])


def can_edit(application: Application, section: str) -> bool:
    return section not in NEEDS_PHOTO or hasattr(application, section)


@transaction.atomic
def save_section(application: Application, section: str, **details):
    model, check = SECTIONS[section]
    if not can_edit(application, section):
        raise RegistrationError("photo_missing", "The user has not uploaded this photo yet.")
    check(details)
    model.objects.update_or_create(application=application, defaults=details)
    Application.objects.filter(pk=application.pk).update(updated_at=timezone.now())


@transaction.atomic
def set_active(application: Application, *, active: bool):
    user = application.user
    user.is_active = active
    user.save(update_fields=["is_active"])
    if not active:
        Token.objects.filter(user=user).delete()


@transaction.atomic
def delete_user(application: Application):
    OtpRequest.objects.filter(phone=application.user.username).delete()
    application.user.delete()  # details, photos and token go with it
