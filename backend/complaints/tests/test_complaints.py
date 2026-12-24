"""Step 13: complaints."""

from datetime import timedelta

import pytest

from complaints import services
from complaints.models import Complaint
from core.clock import today
from core.exceptions import Conflict, DomainError
from core.models import AuditLog, DemoClock, PlatformSetting
from demo import services as demo_tools
from los.tests.conftest import app, demo, mock_mode, person  # noqa: F401  (shared fixtures)
from notify.models import Notification
from recovery.tests.conftest import staff  # noqa: F401

SITA, MAYA = "DEMO-B01", "DEMO-B06"
TEXT = "My payment of 5 January is not shown."


@pytest.fixture
def sita(app):  # noqa: F811
    return app(SITA)


def send(who, **changes):
    return who.post("complaints/", {"topic": "PAYMENT", "text": TEXT} | changes)


def test_a_complaint_and_its_answer(sita, staff):  # noqa: F811
    sent = send(sita)
    assert sent.status_code == 201
    assert sent.json() | {"id": ""} == {
        "id": "",
        "topic": "PAYMENT",
        "text": TEXT,
        "status": "OPEN",
        "sent_on": str(today()),
        "due_on": str(today() + timedelta(days=7)),
        "answer": "",
        "answered_on": None,
    }
    complaint = Complaint.objects.get()
    services.answer(complaint, text=" It is there now. ", actor=staff())
    mine = sita.get(f"complaints/{complaint.pk}/").json()
    assert (mine["status"], mine["answer"]) == ("ANSWERED", "It is there now.")
    assert "staff" not in str(mine)  # the user does not see who answered
    message = Notification.objects.get(user=sita.user, code="complaint_answered")
    assert (message.about, message.about_id) == ("complaint", complaint.pk)
    with pytest.raises(Conflict) as error:
        services.answer(complaint, text="Again", actor=staff())
    assert error.value.code == "already_answered"


def test_the_texts_stay_out_of_the_audit_log(sita, staff):  # noqa: F811
    send(sita)
    services.answer(Complaint.objects.get(), text="Secret answer", actor=staff())
    lines = AuditLog.objects.filter(action__startswith="complaint")
    assert lines.count() == 2
    kept = str(list(lines.values()))
    assert TEXT not in kept
    assert "Secret answer" not in kept
    assert sita.user.username not in kept


def test_only_the_own_ones(sita, app):  # noqa: F811
    complaint = send(sita).json()
    maya = app(MAYA)
    assert maya.get("complaints/").json() == {"results": []}
    assert maya.get(f"complaints/{complaint['id']}/").status_code == 404
    assert len(sita.get("complaints/").json()["results"]) == 1


def test_what_is_refused(sita, staff):  # noqa: F811
    for wrong in ({"text": "  "}, {"text": "x" * 1001}, {"topic": "NONE"}):
        assert send(sita, **wrong).status_code == 400
    assert not Complaint.objects.exists()
    send(sita)
    with pytest.raises(DomainError):
        services.answer(Complaint.objects.get(), text=" ", actor=staff())


def test_the_most_urgent_is_first(sita, app):  # noqa: F811
    send(sita)
    PlatformSetting.objects.filter(key="complaint_days").update(value=2)
    send(app(MAYA))
    first, second = services.listed()
    assert first.user == app(MAYA).user
    DemoClock.objects.create(date=today() + timedelta(days=3))
    assert (services.days_left(first), services.days_left(second)) == (-1, 4)


def test_reset_demo(sita):
    send(sita)
    demo_tools.reset_demo(actor=None)
    assert not Complaint.objects.exists()
