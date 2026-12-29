import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from core import services
from core.exceptions import DomainError
from core.models import AuditLog, Role

PAGES = {
    "users": "Reviewer",
    "mifos": "Finance",
    "rules": "Admin",
    "settings": "Admin",
    "audit": "Auditor",
    "staff": "Admin",
    "balances": "Admin",
    "demo": "Admin",
}


@pytest.mark.parametrize("role", ["Reviewer", "Finance", "Admin", "Auditor", None])
def test_each_role_opens_only_its_pages(staff_client, role):
    client = staff_client(*[role] if role else [])
    for page, needs in PAGES.items():
        allowed = role in (needs, "Admin")
        response = client.get(reverse(f"portal:{page}"))
        assert response.status_code == (200 if allowed else 403), page
        assert b"Demo" in response.content
    first = client.get(reverse("portal:home"), follow=True)
    assert first.status_code == 200


def test_reviewer_cannot_change_settings_or_roles(staff_client):
    client = staff_client("Reviewer")
    for page in ("settings", "scenario", "staff-create"):
        assert client.post(reverse(f"portal:{page}"), {}).status_code == 403, page


def test_app_users_and_staff_have_separate_roles(user):
    staff = get_user_model().objects.create_user("ram", is_staff=True)
    with pytest.raises(DomainError):
        services.set_roles(user, [Role.ADMIN], actor=None)
    with pytest.raises(DomainError):
        services.set_roles(staff, [Role.LENDER], actor=None)


def test_admin_adds_staff_and_changes_roles(staff_client):
    client = staff_client("Admin")
    data = {
        "username": "gita",
        "password1": "himal-river-42",
        "password2": "himal-river-42",
        "roles": ["Reviewer"],
    }
    assert client.post(reverse("portal:staff-create"), data).status_code == 302
    gita = get_user_model().objects.get(username="gita")
    assert services.roles_of(gita) == {"Reviewer"}
    page = reverse("portal:staff-roles", args=[gita.pk])
    client.post(page, {"roles": ["Finance", "Auditor"]})
    assert services.roles_of(gita) == {"Finance", "Auditor"}
    entry = AuditLog.objects.filter(action="roles.changed").first()
    assert (entry.actor, entry.old_value) == ("staff-member", ["Reviewer"])

    me = get_user_model().objects.get(username="staff-member")
    response = client.post(reverse("portal:staff-roles", args=[me.pk]), {"roles": ["Auditor"]})
    assert b"cannot change your own roles" in response.content


def test_deactivated_staff_have_no_role(db):
    staff = get_user_model().objects.create_superuser("ram")
    staff.is_active = False
    assert services.roles_of(staff) == set()
