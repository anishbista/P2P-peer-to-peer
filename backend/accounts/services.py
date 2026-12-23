"""Password login for approved users. See docs/SPEC.md, "Feature: Account login"."""

from datetime import timedelta

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework.authtoken.models import Token

from registration import services as registration
from registration.exceptions import RegistrationError, StepNotAllowed, TooManyRequests
from registration.models import Application, OtpRequest

from .models import LoginGuard

MAX_FAILURES = 5
LOCK_TIME = timedelta(minutes=15)


# --- Guessing protection, shared by the app and the admin portal ---


def count_login_attempt(username: str):
    """Count before checking the password, so parallel guesses cannot pass the limit."""
    now = timezone.now()
    username = username[:150]
    LoginGuard.objects.get_or_create(username=username)
    LoginGuard.objects.filter(username=username, locked_until__lte=now).update(
        failures=0, locked_until=None
    )
    counted = LoginGuard.objects.filter(username=username, failures__lt=MAX_FAILURES).update(
        failures=F("failures") + 1, locked_until=now + LOCK_TIME
    )
    if not counted:
        raise TooManyRequests("login_locked", "Too many wrong attempts. Try again in 15 minutes.")


def clear_login_attempts(username: str):
    LoginGuard.objects.filter(username=username[:150]).delete()


# --- Login and passwords ---


def _require_approved(user) -> Application:
    application = registration.get_application(user)
    if application.status != Application.Status.APPROVED:
        raise StepNotAllowed("not_approved", "Your application has not been approved yet.")
    return application


def login(*, phone: str, password: str) -> tuple[Token, Application]:
    phone = registration.normalize_phone(phone)
    count_login_attempt(phone)
    user = authenticate(username=phone, password=password)
    if user is None:
        raise RegistrationError("login_failed", "The mobile number or password is not correct.")
    registration.refuse_staff(user)
    application = _require_approved(user)
    clear_login_attempts(phone)
    token, _ = Token.objects.get_or_create(user=user)
    return token, application


def _save_password(user, password: str) -> Token:
    """Store the password and replace the token, which signs out the user's other phones."""
    try:
        validate_password(password, user)
    except ValidationError as error:
        raise RegistrationError("password_weak", " ".join(error.messages)) from error
    user.set_password(password)
    user.save(update_fields=["password"])
    Token.objects.filter(user=user).delete()
    return Token.objects.create(user=user)


def set_password(
    user, *, new_password: str, current_password: str = ""
) -> tuple[Token, Application]:
    """Create the first password, or change it if the current one is given."""
    _require_approved(user)
    if user.has_usable_password():
        count_login_attempt(user.username)
        if not user.check_password(current_password):
            raise RegistrationError("password_wrong", "Your current password is not correct.")
        clear_login_attempts(user.username)
    with transaction.atomic():
        token = _save_password(user, new_password)
    return token, registration.get_application(user)


def _find_approved(phone: str):
    return (
        get_user_model()
        .objects.filter(
            username=phone,
            is_active=True,
            is_staff=False,
            is_superuser=False,
            registration__status=Application.Status.APPROVED,
        )
        .first()
    )


def forgot_password(*, phone: str) -> OtpRequest:
    phone = registration.normalize_phone(phone)
    return registration.create_otp(phone, send=_find_approved(phone) is not None)


def reset_password(*, phone: str, code: str, new_password: str) -> tuple[Token, Application]:
    phone = registration.normalize_phone(phone)
    otp = registration.check_otp(phone, code)
    user = _find_approved(phone)
    if user is None:
        raise RegistrationError("otp_invalid", "The code is not correct.")
    with transaction.atomic():
        token = _save_password(user, new_password)
        registration.consume_otp(otp)
    clear_login_attempts(phone)
    return token, registration.get_application(user)
