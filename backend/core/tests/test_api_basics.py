import pytest
from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import override_settings
from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from core.management.commands import docs_check
from core.models import APP_ROLES
from core.services import set_roles
from registration import services as registration
from registration.models import OtpRequest

STATE = reverse("registration-api:state")
LOGIN = reverse("accounts-api:login")
PASSWORD = "himal-river-42"


def test_every_error_has_the_same_shape(user):
    api = APIClient()
    signed_out = api.get(STATE)
    api.credentials(HTTP_AUTHORIZATION=f"Token {Token.objects.get(user=user).key}")
    answers = [
        (signed_out, 401, "not_authenticated", None),
        (api.delete(STATE), 405, "method_not_allowed", None),
        (api.put(reverse("registration-api:personal"), {}), 400, "invalid_input", "ward"),
        (api.post(LOGIN, {"phone": "12", "password": "x"}), 400, "invalid_phone", "phone"),
        (api.post(reverse("registration-api:tds-skip")), 409, "step_out_of_order", None),
    ]
    for response, status, code, field in answers:
        assert response.status_code == status, code
        body = response.json()
        assert set(body) == {"code", "detail", "field"}
        assert (body["code"], body["field"]) == (code, field)
        assert body["detail"]


@override_settings(DEBUG=False)
def test_unknown_api_address(client, db):
    assert client.get("/api/nothing/").json()["code"] == "not_found"
    assert "text/html" in client.get("/nothing/").headers["Content-Type"]


@pytest.fixture
def staff(db):
    """The worst case: a staff login name that is also a phone number."""
    return get_user_model().objects.create_user("+9779812345678", password=PASSWORD, is_staff=True)


def test_staff_login_is_refused_on_the_mobile_api(staff, client):
    answer = client.post(LOGIN, {"phone": "9812345678", "password": PASSWORD})
    assert (answer.status_code, answer.json()["code"]) == (403, "staff_not_allowed")

    registration.request_otp(phone="9812345678", terms_accepted=True)
    code = {"phone": "9812345678", "code": "123456"}
    answer = client.post(reverse("registration-api:otp-verify"), code)
    assert answer.json()["code"] == "staff_not_allowed"

    OtpRequest.objects.all().delete()
    client.post(reverse("accounts-api:password-forgot"), {"phone": "9812345678"})
    reset = code | {"new_password": "another-pass-9"}
    answer = client.post(reverse("accounts-api:password-reset"), reset)
    assert answer.json()["code"] == "otp_invalid"
    staff.refresh_from_db()
    assert staff.check_password(PASSWORD)


def test_staff_token_or_web_session_cannot_use_the_api(staff, client):
    client.force_login(staff)
    assert client.get(STATE).status_code == 401
    token = Token.objects.create(user=staff).key
    answer = APIClient().get(STATE, headers={"Authorization": f"Token {token}"})
    assert (answer.status_code, answer.json()["code"]) == (403, "staff_not_allowed")


def test_borrower_login_is_refused_on_the_web(user, client):
    set_roles(user, APP_ROLES, actor=None)
    user.set_password(PASSWORD)
    user.save()
    login = {"username": user.username, "password": PASSWORD}
    for page in ("portal:login", "admin:login"):
        assert client.post(reverse(page), login).status_code == 200  # the form again
        assert "_auth_user_id" not in client.session
    client.force_login(user)
    for page in ("users", "settings", "audit", "staff", "home"):
        response = client.get(reverse(f"portal:{page}"))
        assert response.status_code == 302, page
        assert reverse("portal:login") in response.url


def test_api_reference(client, db):
    assert client.get(reverse("api-docs")).status_code == 200
    schema = client.get(reverse("schema"), {"format": "json"}).json()
    otp = schema["paths"][reverse("registration-api:otp-request")]["post"]
    assert "Idempotency-Key" in [parameter["name"] for parameter in otp["parameters"]]
    assert "default" in otp["responses"]


def test_docs_check(monkeypatch, tmp_path):
    (tmp_path / "01-x.md").write_text("Code: backend/core/ and backend/portal/")
    assert docs_check.apps_without_page(tmp_path) == [
        "registration",
        "accounts",
        "integrations",
        "cde",
        "notify",
        "payment_accounts",
        "los",
        "market",
        "agreements",
        "loans",
        "money",
        "recovery",
        "reports",
        "complaints",
        "demo",
    ]
    monkeypatch.setattr(docs_check, "apps_without_page", lambda: ["loans"])
    with pytest.raises(CommandError, match="loans"):
        call_command("docs_check")
