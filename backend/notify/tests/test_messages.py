import pytest
from rest_framework.test import APIClient

from los import services as los
from los.tests.conftest import app, demo, mock_mode, person  # noqa: F401  (shared fixtures)
from los.tests.test_staff import approve, ask, reviewer  # noqa: F401  (shared fixtures)
from notify import services
from notify.models import Notification


def test_the_user_is_told_about_every_staff_action(ask, reviewer):  # noqa: F811
    laxmi, request = ask("DEMO-L02")
    los.ask_question(request, text="Where does the money come from?", actor=reviewer)
    laxmi.post(f"lend-requests/{request.pk}/answer/", {"text": "Savings"})
    approve(request, "300000", reviewer)
    answer = laxmi.get("notifications/").json()
    assert answer["unread"] == 2
    assert [message["text"] for message in answer["results"]] == [
        "Your lend request is open for NPR 300,000 of NPR 400,000.",
        "We have a question about your lend request.",
    ]
    newest = answer["results"][0]
    assert (newest["code"], newest["data"]) == (
        "lend_approved_less",
        {"amount": "300,000", "asked": "400,000"},
    )
    assert (newest["about"], newest["about_id"]) == ("lend", str(request.pk))

    anita, borrow = ask("DEMO-B03")
    los.decline(borrow, reason="No", actor=reviewer)
    [message] = anita.get("notifications/").json()["results"]
    assert message["code"] == "borrow_declined"


def test_nothing_is_sent_when_no_person_decided(ask):  # noqa: F811
    ask("DEMO-B01")
    ask("DEMO-B04")
    assert not Notification.objects.exists()


def test_reading(app):  # noqa: F811
    sita, maya = app("DEMO-B01"), app("DEMO-B06")
    first, _ = (services.tell(sita.user, "borrow_question") for _ in range(2))
    other = services.tell(maya.user, "borrow_question")
    # The second came after the app loaded the list, so it stays unread.
    answer = sita.post("notifications/read/", {"up_to": first.pk}).json()
    assert answer["unread"] == 1
    assert [message["is_read"] for message in answer["results"]] == [False, True]
    assert sita.post("notifications/read/", {"up_to": other.pk}).json()["unread"] == 0
    assert maya.get("notifications/").json()["unread"] == 1
    assert APIClient().get("/api/notifications/").status_code == 401


def test_a_message_without_its_amount_is_a_mistake_in_our_code(app):  # noqa: F811
    with pytest.raises(KeyError):
        services.tell(app("DEMO-B01").user, "borrow_approved")
