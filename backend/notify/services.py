"""Messages to app users. They appear inside the app only: no phone pop-ups and no SMS."""

from django.utils import timezone

from core.clock import today

from .models import Notification

# {code: plain English}. The app translates the code; it shows this for a code it does not know.
TEXTS = {
    "borrow_approved": "Your borrow request of NPR {amount} is approved.",
    "borrow_approved_less": "Your borrow request is approved for NPR {amount} of NPR {asked}.",
    "borrow_question": "We have a question about your borrow request.",
    "borrow_declined": "Your borrow request of NPR {amount} is declined.",
    "lend_approved": "Your lend request of NPR {amount} is open.",
    "lend_approved_less": "Your lend request is open for NPR {amount} of NPR {asked}.",
    "lend_question": "We have a question about your lend request.",
    "lend_declined": "Your lend request of NPR {amount} is declined.",
}


def tell(user, code: str, *, about: str = "", about_id=None, **data: str) -> Notification:
    """Call inside the same transaction as the change, so nobody hears of one that was undone."""
    TEXTS[code].format(**data)  # a missing amount fails here, not in the app
    return Notification.objects.create(
        user=user, code=code, data=data, about=about, about_id=about_id, sent_on=today()
    )


def text_of(message: Notification) -> str:
    return TEXTS[message.code].format(**message.data)


def messages_of(user):
    return Notification.objects.filter(user=user)


def unread_count(user) -> int:
    return messages_of(user).filter(read_at=None).count()


def mark_read(user, *, up_to: int):
    """Everything up to the newest message the user has seen, not one that came since."""
    messages_of(user).filter(read_at=None, pk__lte=up_to).update(read_at=timezone.now())


def forget(users):
    """For "Reset demo"."""
    Notification.objects.filter(user__in=users).delete()
