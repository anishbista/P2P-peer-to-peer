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
    "borrow_filled": "Lenders have promised all NPR {amount} of your loan. "
    "Read and sign the agreement now.",
    "borrow_expired": "Your loan of NPR {amount} did not get enough lenders in time.",
    "pledge_filled": "The loan you promised NPR {amount} for has enough lenders. "
    "Read and sign the agreement now.",
    "pledge_returned": "The loan you promised NPR {amount} for will not happen. "
    "No money was moved.",
    "borrow_unsigned": "Not everyone signed the agreement for your loan of NPR {amount} in time.",
    "borrow_sign": "Please sign the agreement for your loan of NPR {amount}. The last day is {until}.",
    "pledge_sign": "Please sign the agreement for the loan you promised NPR {amount} for. "
    "The last day is {until}.",
    "borrow_signed": "Everyone has signed the agreement for your loan of NPR {amount}.",
    "pledge_signed": "Everyone has signed the agreement for the loan you promised NPR {amount} for.",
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
