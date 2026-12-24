"""Complaints of app users. Each gets one answer; for more, the user sends another one."""

from datetime import timedelta

from django.db import transaction
from django.db.models import F

from core.clock import today
from core.exceptions import Conflict, DomainError
from core.services import platform_settings, record
from notify import services as notify

from .models import Complaint

Status = Complaint.Status
TEXT_LENGTH = 1000


def _text(raw: str, problem: str) -> str:
    text = raw.strip()
    if not text:
        raise DomainError("invalid_input", problem, field="text")
    if len(text) > TEXT_LENGTH:
        problem = f"Use at most {TEXT_LENGTH} letters."
        raise DomainError("invalid_input", problem, field="text")
    return text


@transaction.atomic
def send(user, *, topic: str, text: str) -> Complaint:
    if topic not in Complaint.Topic.values:
        raise DomainError("invalid_input", "Choose one of the topics.", field="topic")
    complaint = Complaint.objects.create(
        user=user,
        topic=topic,
        text=_text(text, "Say what went wrong."),
        sent_on=today(),
        due_on=today() + timedelta(days=platform_settings()["complaint_days"]),
    )
    record(user, "complaint.sent", str(complaint), new=str(complaint.status), note=topic)
    return complaint


def of(user):
    return Complaint.objects.filter(user=user)


@transaction.atomic
def answer(complaint: Complaint, *, text: str, actor) -> Complaint:
    complaint = Complaint.objects.select_for_update(of=("self",)).get(pk=complaint.pk)
    if complaint.status != Status.OPEN:
        raise Conflict("already_answered", "This complaint already has an answer.")
    complaint.answer = _text(text, "Type an answer.")
    complaint.status = Status.ANSWERED
    complaint.answered_by_id, complaint.answered_by = actor.pk, actor.username
    complaint.answered_on = today()
    complaint.save()
    record(actor, "complaint.answered", str(complaint), old="OPEN", new=str(complaint.status))
    sent_on = str(complaint.sent_on)
    notify.tell(
        complaint.user,
        "complaint_answered",
        about="complaint",
        about_id=complaint.pk,
        until=sent_on,
    )
    return complaint


# --- What staff see ---


def listed(status: str = Status.OPEN):
    """Open: the one to answer first is on top. Answered: the newest answer first."""
    found = Complaint.objects.filter(status=status).select_related("user__registration__personal")
    if status == Status.OPEN:
        return found.order_by("due_on", "created_at")
    return found.order_by(F("answered_on").desc(), "-created_at")


def find(pk) -> Complaint | None:
    found = Complaint.objects.select_related("user__registration__personal")
    return found.filter(pk=pk).first()


def days_left(complaint: Complaint) -> int:
    """Below zero: the last day to answer is over."""
    return (complaint.due_on - today()).days


def forget(users):
    """For "Reset demo"."""
    Complaint.objects.filter(user__in=users).delete()
