"""Approved users become Mifos customers, through the outbox."""

import json
from io import StringIO

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse

from integrations import services
from integrations.models import MifosCustomer, MockMifosRecord, OutboxItem
from portal import services as portal
from registration import services as registration
from registration.exceptions import StepNotAllowed
from registration.models import Application, PersonalDetail
from registration.tests.conftest import PERSONAL, advance


@pytest.fixture
def application(user):
    advance(user, "biometric")
    return Application.objects.get(user=user)


@pytest.fixture
def customer(application):
    """An approved user who has arrived in Mifos."""
    registration.approve(application.pk, reviewer=None)
    services.send_outbox()
    application.refresh_from_db()
    return application


def client_of(user_id):
    return MockMifosRecord.objects.get(kind="client", reference=f"user-{user_id}")


def another_approved_user(phone):
    user = get_user_model().objects.create_user(phone)
    application = Application.objects.create(user=user, status="approved")
    PersonalDetail.objects.create(application=application, **PERSONAL | {"first_name": "Hari"})
    return user


def everything_saved_about_the_outbox():
    commands = MockMifosRecord.objects.filter(kind="command")
    return json.dumps(
        [*OutboxItem.objects.values(), *commands.values()], default=str, ensure_ascii=False
    )


def test_approval_creates_one_customer(application):
    registration.approve(application.pk, reviewer=None)
    with pytest.raises(StepNotAllowed):
        registration.approve(application.pk, reviewer=None)
    assert not MifosCustomer.objects.exists()
    services.send_outbox()
    services.send_outbox()
    client = client_of(application.user_id)
    assert MockMifosRecord.objects.filter(kind="client").count() == 1
    assert client.data == {"name": "Sita Rai", "phone": "+9779812345678", "closed": False}
    saved = MifosCustomer.objects.get()
    assert (saved.user_id, saved.client_id) == (application.user_id, client.pk)


def test_rejection_creates_nothing(application):
    registration.reject(application.pk, reviewer=None, reason="Blurred photo")
    services.send_outbox()
    assert not OutboxItem.objects.exists()
    assert not MockMifosRecord.objects.exists()


def test_approval_works_while_mifos_is_down(application, settings, pause_is_over):
    settings.MIFOS_MOCK_FAILURE = "no_reply"
    registration.approve(application.pk, reviewer=None)
    services.send_outbox()
    assert services.customer_state(application.user_id)["status"] == "waiting"
    settings.MIFOS_MOCK_FAILURE = ""
    pause_is_over()
    services.send_outbox()
    assert services.customer_state(application.user_id)["client_id"]


def test_command_adds_users_approved_earlier(customer):
    earlier = another_approved_user("+9779800000001")
    first, second = StringIO(), StringIO()
    call_command("create_mifos_customers", stdout=first)
    call_command("create_mifos_customers", stdout=second)
    assert "without a customer: 1" in first.getvalue()
    assert "Sent" in first.getvalue()
    assert second.getvalue().strip() == "Approved users without a customer: 0"
    assert client_of(earlier.pk).data["name"] == "Hari Rai"
    assert MifosCustomer.objects.count() == 2


def test_each_mifos_has_its_own_customers(customer, settings):
    """Customers made in the mock must not hide that the real Mifos has none."""
    settings.MIFOS_MODE = "live"
    assert services.customer_state(customer.user_id)["client_id"] is None
    assert registration.queue_missing_customers() == 1


def test_name_and_phone_follow(customer):
    portal.save_section(customer, "personal", actor=None, **PERSONAL | {"ward": 11})
    customer.user.save()  # nothing that Mifos knows has changed
    assert OutboxItem.objects.count() == 1
    portal.save_section(customer, "personal", actor=None, **PERSONAL | {"last_name": "Gurung"})
    portal.change_phone(customer, actor=None, phone="9800000009")
    services.send_outbox()
    data = client_of(customer.user_id).data
    assert (data["name"], data["phone"]) == ("Sita Gurung", "+9779800000009")


def test_changes_in_django_admin_follow_too(customer, admin_client):
    detail = customer.personal
    page = reverse("admin:registration_personaldetail_change", args=[detail.pk])
    data = PERSONAL | {"application": customer.pk, "first_name": "Gita"}
    assert admin_client.post(page, data).status_code == 302
    services.send_outbox()
    assert client_of(customer.user_id).data["name"] == "Gita Rai"
    # A user with a Mifos record is deleted in the portal, never here.
    page = reverse("admin:auth_user_delete", args=[customer.user_id])
    assert admin_client.post(page, {"post": "yes"}).status_code == 403
    assert get_user_model().objects.filter(pk=customer.user_id).exists()


def test_users_without_customer_send_no_changes(application):
    portal.change_phone(application, actor=None, phone="9800000009")
    portal.delete_user(application, actor=None)
    assert not OutboxItem.objects.exists()


def test_deleting_wipes_the_customer_and_frees_the_phone(customer):
    user_id, phone = customer.user_id, customer.user.username
    portal.delete_user(customer, actor=None)
    services.send_outbox()
    assert client_of(user_id).data == {"name": "Deleted user", "phone": None, "closed": True}
    assert not MifosCustomer.objects.exists()
    newcomer = another_approved_user(phone)
    registration.queue_missing_customers()
    services.send_outbox()
    assert client_of(newcomer.pk).data["phone"] == phone


def test_deleted_before_mifos_heard_of_them(application, settings):
    """The refused first item must not hold back the rest."""
    settings.MIFOS_MOCK_FAILURE = "refused"
    registration.approve(application.pk, reviewer=None)
    services.send_outbox()
    settings.MIFOS_MOCK_FAILURE = ""
    portal.delete_user(application, actor=None)
    services.send_outbox()
    assert {item.status for item in OutboxItem.objects.all()} == {"sent"}
    assert all("skipped" in item.result for item in OutboxItem.objects.all())
    assert not MockMifosRecord.objects.filter(kind="client").exists()


def test_deleted_after_mifos_saved_but_before_we_heard(application, monkeypatch):
    from integrations.mifos.mock import MockMifos

    real = MockMifos.apply

    def lost(self, *args, **kwargs):
        real(self, *args, **kwargs)
        raise services.MifosUnavailable("The line broke.")

    registration.approve(application.pk, reviewer=None)
    monkeypatch.setattr(MockMifos, "apply", lost)
    services.send_outbox()
    monkeypatch.setattr(MockMifos, "apply", real)
    user_id = application.user_id
    portal.delete_user(application, actor=None)
    services.send_outbox()
    assert client_of(user_id).data["name"] == "Deleted user"


def test_no_personal_details_stay_in_the_outbox(customer):
    """These rows are never deleted, so a name or phone could not be removed again."""
    double = another_approved_user("+9779800000001")
    MockMifosRecord.objects.create(
        kind="client", reference="someone-else", data={"phone": double.username}
    )
    registration.queue_missing_customers()
    services.send_outbox()
    refused = OutboxItem.objects.get(status="refused")
    assert refused.last_error == "Client with mobileNo `(phone)` already exists"
    portal.save_section(customer, "personal", actor=None, **PERSONAL | {"last_name": "Gurung"})
    services.send_outbox()
    saved = everything_saved_about_the_outbox()
    for private in ("Sita", "Rai", "Gurung", "Hari", "98123", "98000"):
        assert private not in saved.replace("someone-else", "")


def test_user_page_shows_the_customer(admin_client, application):
    page = reverse("portal:user", args=[application.pk])
    assert b"After approval" in admin_client.get(page).content
    admin_client.post(reverse("portal:user-approve", args=[application.pk]))
    assert b"Waiting</span>" in admin_client.get(page).content
    services.send_outbox()
    number = MifosCustomer.objects.get().client_id
    assert f"{number} (mock)" in admin_client.get(page).content.decode()
