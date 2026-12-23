from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.authtoken.models import Token

from accounts import services
from accounts.models import LoginGuard
from registration import services as registration
from registration.models import OtpRequest
from registration.tests.conftest import advance
from registration.tests.test_services import raises

PHONE = "9812345678"
PASSWORD = "himal-river-42"


@pytest.fixture
def approved(user):
    advance(user, "biometric")
    registration.approve(user.registration.pk, reviewer=None)
    return get_user_model().objects.get(pk=user.pk)


@pytest.fixture
def member(approved):
    services.set_password(approved, new_password=PASSWORD)
    return approved


def test_password_needs_approval(user):
    advance(user, "biometric")
    with raises("not_approved"):
        services.set_password(user, new_password=PASSWORD)


def test_login_after_approval(member):
    token, application = services.login(phone=PHONE, password=PASSWORD)
    assert token.user == application.user == member


@pytest.mark.parametrize("phone", [PHONE, "9800000000"])
def test_unknown_number_and_wrong_password_look_the_same(member, phone):
    for _ in range(5):
        with raises("login_failed"):
            services.login(phone=phone, password="wrong")
    with raises("login_locked"):
        services.login(phone=phone, password=PASSWORD)


def test_lock_ends_after_15_minutes(member):
    for _ in range(5):
        with raises("login_failed"):
            services.login(phone=PHONE, password="wrong")
    LoginGuard.objects.update(locked_until=timezone.now())
    services.login(phone=PHONE, password=PASSWORD)
    assert not LoginGuard.objects.exists()


def test_deactivated_user_cannot_log_in(member):
    member.is_active = False
    member.save()
    with raises("login_failed"):
        services.login(phone=PHONE, password=PASSWORD)


@pytest.mark.parametrize("password", ["short1", "1234567890", "password123"])
def test_weak_passwords(approved, password):
    with raises("password_weak"):
        services.set_password(approved, new_password=password)


def test_changing_password_needs_the_old_one_and_replaces_the_token(member):
    old = Token.objects.get(user=member).key
    with raises("password_wrong"):
        services.set_password(member, new_password="another-pass-9", current_password="nope")
    token, _ = services.set_password(
        member, new_password="another-pass-9", current_password=PASSWORD
    )
    assert token.key != old
    services.login(phone=PHONE, password="another-pass-9")


def test_forgotten_password(member):
    OtpRequest.objects.all().delete()
    services.forgot_password(phone=PHONE)
    with raises("otp_invalid"):  # this code only resets the password
        registration.verify_otp(phone=PHONE, code="123456")
    with raises("password_weak"):  # and is not used up by a weak password
        services.reset_password(phone=PHONE, code="123456", new_password="short")
    services.reset_password(phone=PHONE, code="123456", new_password="another-pass-9")
    services.login(phone=PHONE, password="another-pass-9")
    with raises("otp_expired"):
        services.reset_password(phone=PHONE, code="123456", new_password="third-pass-77")


def test_forgotten_password_for_unknown_number_sends_nothing(db):
    services.forgot_password(phone="9800000000")
    with raises("otp_invalid"):
        services.reset_password(phone="9800000000", code="123456", new_password=PASSWORD)
    with raises("otp_too_soon"):
        services.forgot_password(phone="9800000000")


def test_forgotten_password_before_approval_is_refused(user):
    OtpRequest.objects.update(created_at=timezone.now() - timedelta(minutes=2))
    services.forgot_password(phone=PHONE)
    with raises("otp_invalid"):
        services.reset_password(phone=PHONE, code="123456", new_password=PASSWORD)
