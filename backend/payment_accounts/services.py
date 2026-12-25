"""The account of a person that money comes from and goes to. The bank that checks it is a mock.

People add it when the first money has to move, not before.
"""

import re

from django.contrib.auth import get_user_model
from django.db import transaction

from core.clock import today
from core.exceptions import Conflict, DomainError, NotAllowed
from core.services import record
from integrations import services as integrations
from integrations.outside.interface import Service
from registration import services as registration
from registration.models import Application

from .banks import BANKS
from .models import PaymentAccount

SHORTEST, LONGEST = 8, 20


def account_of(user) -> PaymentAccount | None:
    """The one in use."""
    return PaymentAccount.objects.filter(user=user, replaced_on=None).first()


def needed_from(user) -> PaymentAccount:
    """The account in use, for a payment that starts now."""
    account = account_of(user)
    if account is None:
        raise Conflict("payment_account_needed", "Add your bank account first.")
    return account


def holder_name(user) -> str:
    """The account must be in this name. The ID check has confirmed it."""
    application = registration.get_application(user)
    if application.status != Application.Status.APPROVED:
        raise NotAllowed("not_approved", "Your application has not been approved yet.")
    return application.personal.full_name


def _clean_number(number: str) -> str:
    number = re.sub(r"[\s-]", "", number)
    if not re.fullmatch(rf"[0-9]{{{SHORTEST},{LONGEST}}}", number):
        text = f"Enter {SHORTEST} to {LONGEST} digits."
        raise DomainError("invalid_input", text, field="number")
    return number


def _not_theirs() -> DomainError:
    text = "The bank says that this account is not in your name."
    return DomainError("account_not_yours", text, field="number")


def _check_free(account: PaymentAccount | None):
    if account and account.moves.filter(status="ASKED").exists():
        raise Conflict("account_in_use", "A transfer of yours is under way. Try again later.")


def add(user, *, provider: str, number: str, consent: bool) -> PaymentAccount:
    """The first account, or a new one in place of the old one. The same again changes nothing.

    Do not call it inside a transaction: the check of the bank must stay on record.
    """
    holder = holder_name(user)
    if provider not in BANKS:
        raise DomainError("invalid_input", "Choose one of the banks.", field="provider")
    number = _clean_number(number)
    if not consent:
        raise DomainError(
            "consent_required", "Agree to the check of your bank account first.", field="consent"
        )
    now = account_of(user)
    if now and (now.provider, now.number) == (provider, number):
        return now
    _check_free(now)
    agreed = integrations.give_consent(user, Service.BANK, "Check who owns the bank account")
    if not integrations.owns_account(
        user, consent=agreed, provider=provider, number=number, holder=holder
    ):
        raise _not_theirs()
    with transaction.atomic():
        # Two at the same moment are handled one after the other.
        get_user_model().objects.select_for_update().get(pk=user.pk)
        others = PaymentAccount.objects.filter(provider=provider, number=number, replaced_on=None)
        if others.exclude(user=user).exists():
            raise _not_theirs()
        old = account_of(user)
        _check_free(old)
        if old:
            old.replaced_on = today()
            old.save(update_fields=["replaced_on"])
        account = PaymentAccount.objects.create(
            user=user, provider=provider, number=number, holder=holder, added_on=today()
        )
        # Without the bank and the number: a line of the audit log can never be deleted.
        action = "payment_account.replaced" if old else "payment_account.added"
        record(user, action, str(account), old=str(old) if old else None)
    return account


def forget(users):
    """For "Reset demo", after the transfers."""
    PaymentAccount.objects.filter(user__in=users).delete()
