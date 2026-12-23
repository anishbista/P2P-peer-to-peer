from django.urls import reverse
from rest_framework.test import APIClient

from registration.models import OtpRequest

from .test_services import PASSWORD, PHONE, approved, member  # noqa: F401


def post(name, data, token=None):
    client = APIClient()
    if token:
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
    return client.post(reverse(f"accounts-api:{name}"), data, format="json")


def test_create_password_then_log_in(approved):  # noqa: F811
    assert post("password", {"new_password": PASSWORD}).status_code == 401
    created = post("password", {"new_password": PASSWORD}, approved.auth_token.key)
    assert created.status_code == 200
    assert created.json()["registration"]["has_password"] is True

    session = post("login", {"phone": PHONE, "password": PASSWORD})
    assert session.status_code == 200
    assert session.json()["registration"]["status"] == "approved"
    assert session.json()["token"] == created.json()["token"]


def test_login_failure_has_a_code(db):
    response = post("login", {"phone": PHONE, "password": "wrong"})
    assert response.status_code == 400
    assert response.json()["code"] == "login_failed"


def test_reset_password(member):  # noqa: F811
    OtpRequest.objects.all().delete()
    assert post("password-forgot", {"phone": PHONE}).status_code == 200
    data = {"phone": PHONE, "code": "123456", "new_password": "another-pass-9"}
    assert post("password-reset", data | {"code": "000000"}).json()["code"] == "otp_invalid"
    assert post("password-reset", data).status_code == 200


def test_forgot_password_rejects_a_bad_number(db):
    assert post("password-forgot", {"phone": "12"}).json()["code"] == "invalid_phone"
