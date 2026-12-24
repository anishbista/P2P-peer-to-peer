"""Messages to app users. They appear inside the app only: no phone pop-ups and no SMS."""

from datetime import date

from django.db.models import Max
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
    "borrow_signed": "Everyone has signed the agreement for your loan of NPR {amount}. "
    "Next, you pay the platform fee.",
    "pledge_signed": "Everyone has signed the agreement for the loan you promised NPR {amount} for.",
    "borrow_fee": "Please pay the platform fee of NPR {amount}. The last day is {until}.",
    "borrow_paid": "NPR {amount} was sent to your bank account. Your loan has started.",
    "borrow_refunded": "Your loan of NPR {amount} will not happen. "
    "If you paid the platform fee, you get it back.",
    "pledge_send": "Please send NPR {amount} for the loan you promised it for. "
    "The last day is {until}.",
    "pledge_lent": "The borrower was paid. NPR {amount} of the loan is yours now.",
    "pledge_failed": "Your transfer of NPR {amount} failed, so the loan will not happen. "
    "No money left your bank account.",
    "pledge_refund": "The loan will not happen. Your NPR {amount} is on its way back to you.",
    "pledge_refunded": "NPR {amount} is back in your bank account.",
    "loan_due_soon": "Your next payment of NPR {amount} is due on {until}.",
    "loan_due_today": "Your payment of NPR {amount} is due today, {until}.",
    "loan_payment_arrived": "Your payment of NPR {amount} has arrived. Thank you.",
    "loan_payment_failed": "Your payment of NPR {amount} did not work. "
    "No money left your bank account. Please try again.",
    "loan_late": "NPR {amount} of your loan is late. The oldest payment was due on {until}. "
    "Please pay as soon as you can.",
    "loan_caught_up": "Thank you. Your late payments have arrived, and your loan is up to date.",
    "loan_defaulted": "Your loan is more than {days} days late. Please pay as soon as you can. "
    "You can still pay one instalment at a time.",
    "loan_written_off": "Your lenders now count NPR {amount} of your loan as lost. "
    "You still owe it, and you can still pay it in the app.",
    "loan_closed": "You have paid back your whole loan of NPR {amount}. Thank you.",
    "lent_paid": "NPR {amount} is in your bank account: NPR {principal} of the money you lent "
    "and NPR {interest} interest.",
    "lent_late": "The borrower has not paid the instalment of {until} for the loan you lent "
    "NPR {amount} for. We remind them. You can lose money if they do not pay.",
    "lent_caught_up": "The borrower has paid what was late for the loan you lent NPR {amount} for.",
    "lent_defaulted": "The loan you lent NPR {amount} for is more than {days} days late. "
    "NPR {left} of your money is still out, and you may lose it.",
    "lent_written_off": "The loan you lent NPR {amount} for was written off. "
    "You have lost NPR {lost}. If the borrower still pays, you get your part.",
    "lent_recovered": "NPR {amount} from the loan that was written off is in your bank account: "
    "NPR {principal} of the money you lent and NPR {interest} interest.",
    "complaint_answered": "We have answered the complaint you sent on {until}.",
    "lent_closed": "The borrower has paid back the whole loan that you lent NPR {amount} for.",
}


def tell(user, code: str, *, about: str = "", about_id=None, **data: str) -> Notification:
    """Call inside the same transaction as the change, so nobody hears of one that was undone."""
    TEXTS[code].format(**data)  # a missing amount fails here, not in the app
    return Notification.objects.create(
        user=user, code=code, data=data, about=about, about_id=about_id, sent_on=today()
    )


def was_told(user, code: str, *, about_id, **data: str) -> bool:
    """Whether this message was sent before, with these values in it."""
    same = {f"data__{name}": value for name, value in data.items()}
    return Notification.objects.filter(user=user, code=code, about_id=about_id, **same).exists()


def last_told(user, *codes: str, about_id) -> date | None:
    """The day one of these messages was last sent about this thing."""
    sent = Notification.objects.filter(user=user, code__in=codes, about_id=about_id)
    return sent.aggregate(last=Max("sent_on"))["last"]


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
