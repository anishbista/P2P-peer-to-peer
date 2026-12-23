from django.urls import reverse
from rest_framework.test import APIClient

from registration import services
from registration.models import Application

from .conftest import advance
from .test_services import raises


def test_approve_once(user, admin_user):
    advance(user, "biometric")
    pk = user.registration.pk
    application = services.approve(pk, reviewer=admin_user)
    assert application.status == "approved"
    assert application.reviewed_by == admin_user
    with raises("wrong_status"):
        services.reject(pk, reviewer=admin_user, reason="Too late")


def test_unfinished_application_cannot_be_approved(user, admin_user):
    advance(user, "tds")
    with raises("wrong_status"):
        services.approve(user.registration.pk, reviewer=admin_user)


def test_reject_reopen_and_submit_again(user, admin_user):
    advance(user, "biometric")
    services.set_biometric(user, enabled=False)
    with raises("reason_required"):
        services.reject(user.registration.pk, reviewer=admin_user, reason="  ")
    services.reject(user.registration.pk, reviewer=admin_user, reason="Photo is blurred")
    client = APIClient()
    client.force_authenticate(user)
    state = client.get(reverse("registration-api:state")).json()
    assert (state["status"], state["rejection_reason"]) == ("rejected", "Photo is blurred")

    state = client.post(reverse("registration-api:reopen")).json()
    assert (state["status"], state["current_step"]) == ("in_progress", "review")
    assert client.post(reverse("registration-api:reopen")).status_code == 409
    services.submit(user, declaration_accepted=True)
    assert Application.objects.get().status == "submitted"
    assert services.current_step(services.get_application(user)) == "done"
