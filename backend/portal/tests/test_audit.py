"""Every change staff make to a user is logged, without personal details."""

from django.contrib.auth import get_user_model
from django.urls import reverse

from core.models import AuditLog, IdempotencyRecord
from core.services import roles_of
from registration import services as registration
from registration.models import PersonalDetail

from .test_views import PERSONAL_POST, application, url  # noqa: F401


def log():
    return [(e.action, e.actor, e.old_value, e.new_value, e.note) for e in AuditLog.objects.all()][
        ::-1
    ]


def test_approval_gives_both_roles_and_is_logged(admin_client, application):  # noqa: F811
    admin_client.post(url("user-approve", application.pk))
    user = application.user
    assert roles_of(user) == {"Borrower", "Lender"}
    app_user = f"App user {user.pk}"
    assert log() == [
        ("application.status", app_user, "in_progress", "submitted", ""),
        ("application.status", "admin", "submitted", "approved", ""),
        ("roles.changed", "admin", [], ["Borrower", "Lender"], ""),
    ]
    admin_client.post(url("user-roles", application.pk), {"roles": ["Lender"]})
    assert roles_of(user) == {"Lender"}


def test_rejection_and_reopening_are_logged(admin_client, application):  # noqa: F811
    admin_client.post(url("user-reject", application.pk), {"reason": "Blurred photo"})
    registration.reopen(application.user)
    assert log()[1:] == [
        ("application.status", "admin", "submitted", "rejected", "Blurred photo"),
        ("application.status", f"App user {application.user_id}", "rejected", "in_progress", ""),
    ]


def test_edits_name_the_fields_but_never_the_values(admin_client, application):  # noqa: F811
    page = url("user-edit", application.pk, "personal")
    admin_client.post(page, PERSONAL_POST)  # nothing changed, so nothing is logged
    admin_client.post(page, PERSONAL_POST | {"first_name": "Gita", "ward": "11"})
    admin_client.post(url("user-edit", application.pk, "phone"), {"phone": "9800000009"})
    admin_client.post(url("user-active", application.pk), {"active": "0"})
    admin_client.post(url("user-delete", application.pk))
    assert log()[1:] == [
        ("user.edited", "admin", None, None, "Changed: personal.first_name, personal.ward"),
        ("user.edited", "admin", None, None, "Changed: phone"),
        ("user.active", "admin", True, False, ""),
        ("user.deleted", "admin", None, None, ""),
    ]
    text = " ".join(map(str, AuditLog.objects.values_list()))
    for private in ("Gita", "Sita", "98000", "98123"):
        assert private not in text


def test_deleting_a_user_removes_saved_answers(admin_client, client, application):  # noqa: F811
    IdempotencyRecord.objects.create(
        scope="public", key="k" * 16, body={"phone": application.user.username}
    )
    IdempotencyRecord.objects.create(scope="user:1", key="k" * 16, user=application.user)
    admin_client.post(url("user-delete", application.pk))
    assert not IdempotencyRecord.objects.exists()


def test_changes_in_django_admin_are_logged(admin_client, application):  # noqa: F811
    detail = PersonalDetail.objects.get()
    page = reverse("admin:registration_personaldetail_change", args=[detail.pk])
    data = PERSONAL_POST | {"application": application.pk, "first_name": "Gita"}
    assert admin_client.post(page, data).status_code == 302
    entry = AuditLog.objects.first()
    assert (entry.action, entry.actor) == ("admin.changed", "admin")
    assert entry.target == f"User {application.user_id}"
    assert "First name" in entry.note
    assert "Gita" not in entry.note


def test_roles_cannot_be_changed_in_django_admin(admin_client, application):  # noqa: F811
    user = application.user
    page = reverse("admin:auth_user_change", args=[user.pk])
    data = {
        "username": user.username,
        "is_active": "on",
        "is_staff": "on",
        "is_superuser": "on",
        "date_joined_0": "2026-01-01",
        "date_joined_1": "10:00",
    }
    assert admin_client.post(page, data).status_code == 302
    user = get_user_model().objects.get(pk=user.pk)
    assert not user.is_staff
    assert not user.is_superuser
