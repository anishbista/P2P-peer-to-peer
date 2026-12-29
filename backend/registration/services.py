"""Registration (KYC) business rules. See docs/SPEC.md, "Feature: Registration"."""

import re
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password, make_password
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework.authtoken.models import Token

from core.clock import today
from core.exceptions import NotAllowed
from core.models import APP_ROLES, is_app_user
from core.services import record, set_roles
from integrations import services as integrations
from integrations.outside.interface import IdResult, Service

from . import providers
from .exceptions import RegistrationError, StepNotAllowed, TooManyRequests
from .models import (
    Application,
    FaceCheck,
    IncomeDetail,
    NidDocument,
    OtpRequest,
    PersonalDetail,
    TdsCertificate,
)

OTP_LIFETIME = timedelta(minutes=5)
OTP_RESEND_AFTER = timedelta(seconds=60)
OTP_MAX_ATTEMPTS = 5
MINIMUM_AGE = 18
ID_CHECK_PURPOSE = "To confirm the user's identity during sign-up"
ID_PROBLEMS = {
    IdResult.MISMATCH: (
        "nid_mismatch",
        "The name or birth date does not match the National ID register.",
    ),
    IdResult.NOT_FOUND: ("nid_not_found", "This National ID number is not in the register."),
    IdResult.ALREADY_USED: ("nid_used", "Another account already uses this National ID."),
}
MAX_IMAGE_BYTES = 5 * 1024 * 1024
STEPS = ["personal", "nid_upload", "nid_confirm", "face", "income", "tds", "review", "biometric"]


# --- Steps 1 and 2: mobile number and OTP ---


def normalize_phone(raw: str) -> str:
    phone = re.sub(r"[\s-]", "", raw)
    phone = re.sub(r"^(\+?977)(?=\d{10}$)", "", phone)
    if not re.fullmatch(r"9[78][0-9]{8}", phone):
        raise RegistrationError("invalid_phone", "Enter a valid Nepali mobile number.", "phone")
    return f"+977{phone}"


def request_otp(*, phone: str, terms_accepted: bool) -> OtpRequest:
    if not terms_accepted:
        raise RegistrationError("terms_required", "Accept the terms and conditions to continue.")
    return create_otp(normalize_phone(phone), terms_version=settings.TERMS_VERSION)


def create_otp(
    phone: str, *, terms_version: str = "", purpose: str = "", send: bool = True
) -> OtpRequest:
    now = timezone.now()
    # Per purpose: a code to log in must not hold up the code to sign.
    earlier = OtpRequest.objects.filter(phone=phone, purpose=purpose)
    if earlier.filter(created_at__gt=now - OTP_RESEND_AFTER).exists():
        raise TooManyRequests("otp_too_soon", "Wait a minute before requesting another code.")
    # An unknown number gets no SMS, but is recorded the same way so nobody can tell.
    sent = providers.send_otp(phone, OTP_LIFETIME) if send else None
    return OtpRequest.objects.create(
        phone=phone,
        code_hash=make_password(sent.code if sent else None),
        terms_version=terms_version,
        purpose=purpose,
        created_at=now,
        expires_at=now + (sent.lifetime if sent else OTP_LIFETIME),
    )


def code_just_sent(phone: str, *, purpose: str) -> bool:
    """A code for this purpose is less than a minute old and can still be used."""
    now = timezone.now()
    return OtpRequest.objects.filter(
        phone=phone,
        purpose=purpose,
        created_at__gt=now - OTP_RESEND_AFTER,
        expires_at__gt=now,
        consumed_at=None,
        attempts__lt=OTP_MAX_ATTEMPTS,
    ).exists()


def check_otp(phone: str, code: str, *, purpose: str = "") -> OtpRequest:
    """Return the matching unused code. Every call counts as an attempt.

    Not inside a transaction that may be undone, or wrong attempts are forgotten.
    """
    sent = OtpRequest.objects.filter(phone=phone, purpose=purpose)
    otp = sent.order_by("-created_at", "-pk").first()
    if otp is None or otp.consumed_at or otp.expires_at <= timezone.now():
        raise RegistrationError("otp_expired", "This code has expired. Request a new one.")
    # Count the attempt before checking, so parallel guesses cannot pass the limit.
    counted = OtpRequest.objects.filter(pk=otp.pk, attempts__lt=OTP_MAX_ATTEMPTS).update(
        attempts=F("attempts") + 1
    )
    if not counted:
        raise TooManyRequests("otp_locked", "Too many wrong attempts. Request a new code.")
    if not check_password(code, otp.code_hash):
        raise RegistrationError("otp_invalid", "The code is not correct.")
    return otp


def consume_otp(otp: OtpRequest):
    """Use the code up. Call inside a transaction with whatever the code allows."""
    if not OtpRequest.objects.filter(pk=otp.pk, consumed_at=None).update(
        consumed_at=timezone.now()
    ):
        raise RegistrationError("otp_expired", "This code has expired. Request a new one.")


def verify_otp(*, phone: str, code: str) -> tuple[Token, Application]:
    phone = normalize_phone(phone)
    otp = check_otp(phone, code)
    if not otp.terms_version:  # a "forgot password" code; those skip the terms
        raise RegistrationError("otp_invalid", "The code is not correct.")
    with transaction.atomic():
        consume_otp(otp)
        user, created = get_user_model().objects.get_or_create(username=phone)
        if created:
            user.set_unusable_password()
            user.save(update_fields=["password"])
        refuse_staff(user)
        if not user.is_active:
            raise RegistrationError("account_disabled", "This account is disabled.")
        application, _ = Application.objects.get_or_create(
            user=user,
            defaults={"terms_version": otp.terms_version, "terms_accepted_at": otp.created_at},
        )
        if application.terms_accepted_at is None:
            application.terms_version = otp.terms_version
            application.terms_accepted_at = otp.created_at
            application.save(update_fields=["terms_version", "terms_accepted_at", "updated_at"])
        token, _ = Token.objects.get_or_create(user=user)
    return token, application


def refuse_staff(user):
    """Staff work in the web portal only, even if a staff login name is a phone number."""
    if not is_app_user(user):
        raise NotAllowed(
            "staff_not_allowed", "Staff accounts work in the web portal, not in the app."
        )


def audit_name(application: Application) -> str:
    """How the audit log names a user. No phone number or name: the log cannot be cleaned."""
    return f"User {application.user_id}"


# --- Progress ---


def get_application(user) -> Application:
    application = (
        Application.objects.select_related("user", "personal", "nid", "face", "income", "tds")
        .filter(user=user)
        .first()
    )
    if application is None:
        raise StepNotAllowed("not_registered", "Start registration with your mobile number.")
    return application


def completed_steps(application: Application) -> dict[str, bool]:
    """Derived from the saved data, so progress can never disagree with it."""
    nid = getattr(application, "nid", None)
    tds = getattr(application, "tds", None)
    return {
        "personal": hasattr(application, "personal"),
        "nid_upload": nid is not None,
        "nid_confirm": nid is not None and nid.confirmed_at is not None,
        "face": hasattr(application, "face"),
        "income": hasattr(application, "income"),
        "tds": application.tds_skipped or (tds is not None and tds.confirmed_at is not None),
        "review": application.status != Application.Status.IN_PROGRESS,
        "biometric": application.biometric_enabled is not None,
    }


def current_step(application: Application) -> str:
    done = completed_steps(application)
    return next((step for step in STEPS if not done[step]), "done")


def _open_step(user, step: str) -> Application:
    """Lock the application and check that `step` may be saved now. Call inside a transaction."""
    Application.objects.select_for_update().filter(user=user).first()
    application = get_application(user)
    submitted = application.status != Application.Status.IN_PROGRESS
    if submitted and step != "biometric":
        raise StepNotAllowed("already_submitted", "This application was already submitted.")
    done = completed_steps(application)
    if not all(done[previous] for previous in STEPS[: STEPS.index(step)]):
        raise StepNotAllowed("step_out_of_order", "Complete the earlier steps first.")
    return application


# --- Shared checks ---


def _check_adult(date_of_birth: date):
    now = today()
    had_birthday = (now.month, now.day) >= (date_of_birth.month, date_of_birth.day)
    age = now.year - date_of_birth.year - (0 if had_birthday else 1)
    if age < MINIMUM_AGE:
        raise RegistrationError("under_age", "You must be at least 18 years old.", "date_of_birth")


def _check_pan(pan: str):
    if not re.fullmatch(r"[0-9]{9}", pan):
        raise RegistrationError("invalid_pan", "PAN must be 9 digits.", "pan")


def _check_not_negative(*amounts: Decimal | None):
    if any(amount is not None and amount < 0 for amount in amounts):
        raise RegistrationError("invalid_amount", "Amounts cannot be negative.")


def _check_image(upload):
    if upload.size > MAX_IMAGE_BYTES:
        raise RegistrationError("image_too_large", "The image must be 5 MB or smaller.")
    if upload.image.format not in ("JPEG", "PNG"):
        raise RegistrationError("image_type", "Upload a JPEG or PNG image.")


def check_personal(details: dict):
    _check_adult(details["date_of_birth"])


def check_nid(details: dict):
    _check_adult(details["date_of_birth"])


def check_income(details: dict):
    if details["source"] == IncomeDetail.Source.SALARY:
        required = ("organization", "designation", "employment_type", "pan")
        if not all(details.get(field) for field in required):
            raise RegistrationError(
                "employment_required", "Enter your organization, designation, job type and PAN."
            )
    if details.get("pan"):
        _check_pan(details["pan"])
    _check_not_negative(details["monthly_income"], details.get("other_income"))


def check_tds(details: dict):
    _check_pan(details["pan"])
    _check_not_negative(details["gross_income"], details["tax_deducted"])
    if details["tax_deducted"] > details["gross_income"]:
        raise RegistrationError("tax_exceeds_income", "Tax deducted cannot exceed gross income.")


# --- Steps 3 to 10 ---


@transaction.atomic
def save_personal(user, **details) -> Application:
    application = _open_step(user, "personal")
    check_personal(details)
    PersonalDetail.objects.update_or_create(application=application, defaults=details)
    return get_application(user)


@transaction.atomic
def upload_nid(user, *, front_image) -> Application:
    """Save the card and extract its data. A new card needs confirming and a new face scan."""
    application = _open_step(user, "nid_upload")
    _check_image(front_image)
    extracted = providers.extract_nid(front_image, application.personal)
    if hasattr(application, "nid"):
        application.nid.delete()
    if hasattr(application, "face"):
        application.face.delete()
    NidDocument.objects.create(application=application, front_image=front_image, **extracted)
    return get_application(user)


def _id_number_taken(application: Application, number: str) -> bool:
    others = NidDocument.objects.filter(nid_number=number, confirmed_at__isnull=False)
    return others.exclude(application=application).exists()


def confirm_nid(user, *, consent: bool, **details) -> Application:
    """Compare the details with the National ID register, then save them.

    Not one transaction: the consent and the check stay on record when the answer is no.
    """
    with transaction.atomic():
        application = _open_step(user, "nid_confirm")
        check_nid(details)
        if not consent:
            raise RegistrationError(
                "consent_required", "Agree to the National ID check to continue.", "consent"
            )
        card = application.nid.pk
        given = integrations.give_consent(user, Service.NATIONAL_ID, ID_CHECK_PURPOSE)
    result = integrations.check_national_id(
        user,
        consent=given,
        number=details["nid_number"],
        full_name=details["full_name"],
        date_of_birth=details["date_of_birth"],
    )
    if result == IdResult.MATCH and _id_number_taken(application, details["nid_number"]):
        result = IdResult.ALREADY_USED
    if result != IdResult.MATCH:
        raise RegistrationError(*ID_PROBLEMS[result])
    with transaction.atomic():
        application = _open_step(user, "nid_confirm")
        # The photo may have been replaced while the register was asked.
        if not NidDocument.objects.filter(application=application, pk=card).update(
            **details, confirmed_at=timezone.now()
        ):
            raise StepNotAllowed("step_out_of_order", "Check the new photo's details first.")
    return get_application(user)


@transaction.atomic
def verify_face(user, *, selfie) -> Application:
    application = _open_step(user, "face")
    _check_image(selfie)
    if not providers.check_liveness(selfie, application.nid.front_image):
        raise RegistrationError("face_not_verified", "We could not verify your face. Try again.")
    if hasattr(application, "face"):
        application.face.delete()
    FaceCheck.objects.create(application=application, selfie=selfie, verified_at=timezone.now())
    return get_application(user)


@transaction.atomic
def save_income(user, **details) -> Application:
    application = _open_step(user, "income")
    check_income(details)
    IncomeDetail.objects.update_or_create(application=application, defaults=details)
    return get_application(user)


def _remove_tds(application: Application):
    if hasattr(application, "tds"):
        application.tds.delete()


@transaction.atomic
def upload_tds(user, *, image) -> Application:
    application = _open_step(user, "tds")
    _check_image(image)
    extracted = providers.extract_tds(image, application.income, today())
    _remove_tds(application)
    TdsCertificate.objects.create(application=application, image=image, **extracted)
    Application.objects.filter(pk=application.pk).update(tds_skipped=False)
    return get_application(user)


@transaction.atomic
def confirm_tds(user, **details) -> Application:
    application = _open_step(user, "tds")
    if not hasattr(application, "tds"):
        raise StepNotAllowed("step_out_of_order", "Upload the TDS certificate first.")
    check_tds(details)
    TdsCertificate.objects.filter(application=application).update(
        **details, confirmed_at=timezone.now()
    )
    return get_application(user)


@transaction.atomic
def skip_tds(user) -> Application:
    application = _open_step(user, "tds")
    _remove_tds(application)
    Application.objects.filter(pk=application.pk).update(tds_skipped=True)
    return get_application(user)


@transaction.atomic
def submit(user, *, declaration_accepted: bool) -> Application:
    application = _open_step(user, "review")
    if not declaration_accepted:
        raise RegistrationError("declaration_required", "Confirm that your details are correct.")
    application.status = Application.Status.SUBMITTED
    application.submitted_at = timezone.now()
    application.save(update_fields=["status", "submitted_at", "updated_at"])
    _log_status(user, application, old=Application.Status.IN_PROGRESS)
    return get_application(user)


@transaction.atomic
def set_biometric(user, *, enabled: bool) -> Application:
    application = _open_step(user, "biometric")
    application.biometric_enabled = enabled
    application.save(update_fields=["biometric_enabled", "updated_at"])
    return get_application(user)


# --- Admin review ---


def _lock_with_status(application_id: int, status: str) -> Application:
    application = Application.objects.select_for_update().get(pk=application_id)
    if application.status != status:
        raise StepNotAllowed("wrong_status", "This application's status has already changed.")
    return application


def _log_status(actor, application: Application, *, old: str, note: str = ""):
    record(
        actor,
        "application.status",
        audit_name(application),
        old=str(old),
        new=str(application.status),
        note=note,
    )


def _decide(application_id: int, *, reviewer, status: str, reason: str = "") -> Application:
    application = _lock_with_status(application_id, Application.Status.SUBMITTED)
    application.status = status
    application.rejection_reason = reason
    application.reviewed_by = reviewer
    application.reviewed_at = timezone.now()
    application.save()
    _log_status(reviewer, application, old=Application.Status.SUBMITTED, note=reason)
    return application


@transaction.atomic
def approve(application_id: int, *, reviewer) -> Application:
    """An approved user may both borrow and lend. An Admin can take either role away."""
    application = _decide(application_id, reviewer=reviewer, status=Application.Status.APPROVED)
    set_roles(application.user, APP_ROLES, actor=reviewer)
    integrations.queue_customer(application.user_id)
    return application


@transaction.atomic
def queue_missing_customers() -> int:
    """Ask Mifos for a customer for each approved user who has none. Returns how many."""
    approved = Application.objects.filter(status=Application.Status.APPROVED).order_by("pk")
    missing = integrations.users_without_customer(approved.values_list("user_id", flat=True))
    for user_id in missing:
        integrations.queue_customer(user_id)
    return len(missing)


@transaction.atomic
def reject(application_id: int, *, reviewer, reason: str) -> Application:
    reason = reason.strip()
    if not reason:
        raise RegistrationError("reason_required", "Enter a reason. The user will see it.")
    return _decide(
        application_id, reviewer=reviewer, status=Application.Status.REJECTED, reason=reason
    )


@transaction.atomic
def reopen(user) -> Application:
    """Let a rejected user correct their details and submit again."""
    application = _lock_with_status(get_application(user).pk, Application.Status.REJECTED)
    application.status = Application.Status.IN_PROGRESS
    application.submitted_at = None
    application.save(update_fields=["status", "submitted_at", "updated_at"])
    _log_status(user, application, old=Application.Status.REJECTED)
    return get_application(user)
