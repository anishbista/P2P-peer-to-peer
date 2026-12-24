import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from accounts import services as accounts
from registration import services as registration
from registration.models import Application, OtpRequest
from registration.tests.conftest import INCOME, PERSONAL, TDS, advance, checked_image

PERSONAL_POST = PERSONAL | {"date_of_birth": "1995-05-01"}


def url(name, *args):
    return reverse(f"portal:{name}", args=args)


@pytest.fixture
def application(user):
    advance(user, "biometric")
    return Application.objects.get(user=user)


def test_every_page_is_staff_only(client, application):
    pk = application.pk
    pages = [
        url("users"),
        url("user-create"),
        url("user", pk),
        url("user-edit", pk, "personal"),
        url("photo", pk, "nid"),
        url("user-delete", pk),
    ]
    actions = [url(f"user-{name}", pk) for name in ("approve", "reject", "active", "delete")]
    for signed_in in (False, True):  # a registered app user is not staff
        if signed_in:
            client.force_login(application.user)
        for page in pages:
            assert client.get(page).status_code == 302, page
        for action in actions:
            assert client.post(action, {"reason": "x"}).status_code == 302, action
    application.refresh_from_db()
    assert application.status == "submitted"


def test_admin_login_and_lock(client, admin_user):
    data = {"username": "admin", "password": "wrong"}
    for _ in range(4):
        client.post(url("login"), data)
    client.post(url("login"), {"username": "admin", "password": ""})  # must not reset the count
    client.post(url("login"), data)
    response = client.post(url("login"), {"username": "admin", "password": "password"})
    assert b"Too many wrong attempts" in response.content
    accounts.clear_login_attempts("admin")
    response = client.post(url("login"), {"username": "admin", "password": "password"})
    assert response.url == url("home")
    assert client.get(url("home")).url == url("dashboard")


def test_app_user_cannot_use_admin_login(client, application):
    registration.approve(application.pk, reviewer=None)
    accounts.set_password(application.user, new_password="himal-river-42")
    data = {"username": application.user.username, "password": "himal-river-42"}
    assert client.post(url("login"), data).status_code == 200  # the form again, not a redirect


def test_list_search_and_filter(admin_client, application):
    def found(**query):
        return application.user.username in admin_client.get(url("users"), query).content.decode()

    assert found()
    assert found(q="sita rai")
    assert found(q="98123")
    assert found(q="123-456", status="submitted")
    assert not found(q="hari")
    assert not found(status="approved")
    assert b"admin</td>" not in admin_client.get(url("users")).content


def test_detail_shows_everything(admin_client, user):
    advance(user, "tds")
    registration.upload_tds(user, image=checked_image())
    content = admin_client.get(url("user", user.registration.pk)).content.decode()
    for text in ["Sita Rai", "123-456-789-0", "NPR 80,000.00", "Engineer", "Bagmati", "2082/83"]:
        assert text in content


def test_photo_is_private(admin_client, application):
    response = admin_client.get(url("photo", application.pk, "nid"))
    assert response.status_code == 200
    assert "no-store" in response["Cache-Control"]
    assert admin_client.get(url("photo", application.pk, "tds")).status_code == 404
    assert admin_client.get(url("photo", application.pk, "user")).status_code == 404


def test_approve(admin_client, admin_user, application):
    response = admin_client.post(url("user-approve", application.pk), follow=True)
    assert b"Approved. The user can now" in response.content
    application.refresh_from_db()
    assert (application.status, application.reviewed_by) == ("approved", admin_user)
    response = admin_client.post(url("user-approve", application.pk), follow=True)
    assert b"status has already changed" in response.content


def test_reject_needs_a_reason(admin_client, application):
    response = admin_client.post(url("user-reject", application.pk), {"reason": ""}, follow=True)
    assert b"Enter a reason" in response.content
    admin_client.post(url("user-reject", application.pk), {"reason": "Blurred photo"})
    application.refresh_from_db()
    assert (application.status, application.rejection_reason) == ("rejected", "Blurred photo")


def test_added_user_continues_in_the_app(admin_client, db):
    data = PERSONAL_POST | {"phone": "9800000001"}
    response = admin_client.post(url("user-create"), data)
    application = Application.objects.get()
    assert response.url == url("user", application.pk)
    assert application.terms_accepted_at is None

    registration.request_otp(phone="9800000001", terms_accepted=True)
    _, application = registration.verify_otp(phone="9800000001", code="123456")
    assert application.terms_accepted_at is not None
    assert registration.current_step(application) == "nid_upload"

    response = admin_client.post(url("user-create"), data)
    assert b"already has this mobile number" in response.content


@pytest.mark.parametrize(
    ("section", "data", "error"),
    [
        ("personal", PERSONAL_POST | {"first_name": "Gita"}, None),
        ("personal", PERSONAL_POST | {"date_of_birth": "2020-01-01"}, b"at least 18"),
        ("personal", PERSONAL_POST | {"ward": 40}, b"less than or equal to 33"),
        ("income", INCOME | {"other_income": "", "monthly_income": "90000"}, None),
        ("income", INCOME | {"other_income": "", "pan": "12"}, b"PAN must be 9 digits"),
        ("nid", {"nid_number": ""}, b"This field is required"),
        ("phone", {"phone": "9800000009"}, None),
        ("phone", {"phone": "12"}, b"valid Nepali mobile number"),
    ],
)
def test_edit(admin_client, application, section, data, error):
    page = url("user-edit", application.pk, section)
    assert admin_client.get(page).status_code == 200
    response = admin_client.post(page, data)
    if error:
        assert error in response.content
    else:
        assert response.status_code == 302
        application.refresh_from_db()
        assert application.status == "submitted"


def test_tds_can_be_edited_only_after_upload(admin_client, user):
    advance(user, "tds")
    page = url("user-edit", user.registration.pk, "tds")
    assert admin_client.get(page).status_code == 404
    registration.upload_tds(user, image=checked_image())
    assert admin_client.post(page, TDS | {"tax_deducted": "100.00"}).status_code == 302


def test_deactivate_signs_out_and_activate_restores(admin_client, application):
    page = url("user-active", application.pk)
    admin_client.post(page, {"active": "0"})
    user = get_user_model().objects.get(pk=application.user_id)
    assert not user.is_active
    assert not hasattr(user, "auth_token")
    admin_client.post(page, {"active": "1"})
    user.refresh_from_db()
    assert user.is_active


def test_delete_removes_photos_too(
    admin_client, application, private_media, django_capture_on_commit_callbacks
):
    page = url("user-delete", application.pk)
    assert admin_client.get(page).status_code == 200
    assert Application.objects.exists()
    assert len(list(private_media.rglob("*.png"))) == 2
    with django_capture_on_commit_callbacks(execute=True):
        admin_client.post(page)
    assert not Application.objects.exists()
    assert not get_user_model().objects.filter(pk=application.user_id).exists()
    assert not OtpRequest.objects.exists()
    assert not list(private_media.rglob("*.png"))
