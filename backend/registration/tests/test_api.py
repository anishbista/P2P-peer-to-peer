import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from registration import services

from .conftest import INCOME, NID, PERSONAL, TDS, advance, image_file


def url(name):
    return reverse(f"registration-api:{name}")


@pytest.fixture
def api(user):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Token {user.auth_token.key}")
    return client


def test_whole_flow_over_http(db):
    client = APIClient()
    phone = {"phone": "9812345678"}
    assert client.post(url("otp-request"), phone | {"terms_accepted": True}).status_code == 200
    session = client.post(url("otp-verify"), phone | {"code": "123456"}).json()
    assert session["registration"]["current_step"] == "personal"
    client.credentials(HTTP_AUTHORIZATION=f"Token {session['token']}")

    calls = [
        ("put", "personal", PERSONAL, "json", "nid_upload"),
        ("post", "nid", {"front_image": image_file()}, "multipart", "nid_confirm"),
        ("put", "nid-confirm", NID | {"consent": True}, "json", "face"),
        ("post", "face", {"selfie": image_file()}, "multipart", "income"),
        ("put", "income", INCOME, "json", "tds"),
        ("post", "tds", {"image": image_file()}, "multipart", "tds"),
        ("put", "tds-confirm", TDS, "json", "review"),
        ("post", "submit", {"declaration_accepted": True}, "json", "biometric"),
        ("put", "biometric", {"enabled": False}, "json", "done"),
    ]
    for method, name, data, fmt, next_step in calls:
        response = getattr(client, method)(url(name), data, format=fmt)
        assert response.status_code == 200, (name, response.content)
        assert response.json()["current_step"] == next_step

    state = client.get(url("state")).json()
    assert state["status"] == "submitted"
    assert state["income"]["monthly_income"] == "80000.00"  # money is a string
    assert "image" not in str(state)


def test_domain_errors_have_a_code(db):
    response = APIClient().post(url("otp-request"), {"phone": "123", "terms_accepted": True})
    assert response.status_code == 400
    assert response.json()["code"] == "invalid_phone"


@pytest.mark.parametrize(
    ("method", "name"),
    [
        ("get", "state"),
        ("put", "personal"),
        ("post", "nid"),
        ("put", "nid-confirm"),
        ("post", "face"),
        ("put", "income"),
        ("post", "tds"),
        ("put", "tds-confirm"),
        ("post", "tds-skip"),
        ("post", "submit"),
        ("put", "biometric"),
    ],
)
def test_token_is_required(db, method, name):
    assert getattr(APIClient(), method)(url(name)).status_code == 401


@pytest.mark.parametrize(
    ("method", "name", "data", "fmt"),
    [
        ("put", "personal", PERSONAL | {"ward": 0}, "json"),
        ("post", "nid", {}, "multipart"),
        ("put", "nid-confirm", NID | {"consent": True, "full_name": ""}, "json"),
        ("post", "face", {}, "multipart"),
        ("put", "income", INCOME | {"source": "nope"}, "json"),
        ("post", "tds", {}, "multipart"),
        ("put", "tds-confirm", TDS | {"fiscal_year": "2082"}, "json"),
        ("post", "submit", {}, "json"),
        ("put", "biometric", {}, "json"),
    ],
)
def test_invalid_input_is_rejected(api, method, name, data, fmt):
    assert getattr(api, method)(url(name), data, format=fmt).status_code == 400


def test_skip_tds(api, user):
    assert api.post(url("tds-skip")).status_code == 409
    advance(user, "tds")
    assert api.post(url("tds-skip")).json()["tds_skipped"] is True


def test_users_only_see_their_own_data(api, user):
    advance(user, "nid_upload")
    services.request_otp(phone="9712345678", terms_accepted=True)
    token, _ = services.verify_otp(phone="9712345678", code="123456")
    other = APIClient()
    other.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
    assert other.get(url("state")).json()["personal"] is None
