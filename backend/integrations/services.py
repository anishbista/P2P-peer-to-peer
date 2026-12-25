"""Mifos and its outbox. Pages, commands and later steps all call these functions."""

import json
import uuid
from dataclasses import asdict
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.db.models import Exists, OuterRef, Q
from django.utils import timezone

from core.clock import today
from core.exceptions import Conflict, DomainError
from core.services import platform_settings, record

from .mifos import get_client
from .mifos.interface import (
    ACTIONS,
    CUSTOMER_CLOSE,
    CUSTOMER_CREATE,
    CUSTOMER_UPDATE,
    ESCROW_ACCOUNTS,
    ESCROW_DEPOSIT,
    ESCROW_WITHDRAWAL,
    LOAN_APPROVE,
    LOAN_CREATE,
    LOAN_DISBURSE,
    LOAN_PAY_OFF,
    LOAN_RECOVER,
    LOAN_REPAY,
    LOAN_WRITE_OFF,
    PRODUCT_TERMS,
    MifosLoan,
    MifosRefused,
    MifosStatus,
    MifosUnavailable,
    Payoff,
    ProductTerms,
    Schedule,
    SetupItem,
)
from .models import Consent, MifosCustomer, MockPerson, OutboxItem, ServiceCall
from .outside import get_service
from .outside.interface import (
    BankReport,
    BureauReport,
    IdResult,
    IncomeReport,
    PaymentMessage,
    Person,
    SentCode,
    Service,
)

FIRST_PAUSE = timedelta(seconds=10)
LONGEST_PAUSE = timedelta(minutes=15)
# Due for this long without being tried means that no sender is running.
SENDER_SILENT_AFTER = timedelta(minutes=1)


# --- Mifos ---


def mifos_status() -> tuple[MifosStatus | None, str]:
    """The status, or None and the reason there is no connection."""
    try:
        return get_client().status(), ""
    except (MifosUnavailable, MifosRefused) as error:
        return None, error.message


def product_terms(values: dict) -> ProductTerms:
    return ProductTerms(
        min_loan_amount=values["min_loan_amount"],
        min_term_months=values["min_term_months"],
        max_term_months=values["max_term_months"],
        max_rate_pct=values["max_rate_pct"],
    )


def set_mifos_date(date: date | None):
    """Move the business date of Mifos. None: follow the calendar again."""
    get_client().set_business_date(date)


def run_mifos_end_of_day():
    get_client().run_end_of_day()


def setup_mifos() -> list[SetupItem]:
    return get_client().setup(product_terms(platform_settings()))


def preview_schedule(
    *, amount: Decimal, rate_pct: Decimal, months: int, start: date | None = None
) -> Schedule:
    """Mifos works out the schedule. Nothing is saved."""
    return get_client().preview_schedule(
        amount=amount, rate_pct=rate_pct, months=months, start=start or today()
    )


def loan_in_mifos(reference: str) -> MifosLoan | None:
    return get_client().loan(reference)


def payoff_in_mifos(reference: str, on: date) -> Payoff:
    """What closes the loan on this day. Only right when nothing about it is still unsent."""
    return get_client().payoff(reference, on)


def escrow_balance_in_mifos(account: str) -> Decimal:
    return get_client().escrow_balance(account)


# --- Outbox: adding ---


def enqueue(action: str, payload: dict, *, key: str, group: str = "") -> OutboxItem:
    """Save a change for Mifos. Call inside the transaction of the change it belongs to.

    `key` names the action: asking again with the same key returns the first item.
    """
    if action not in ACTIONS:
        raise ValueError(f"Unknown outbox action: {action}")
    payload = json.loads(json.dumps(payload, cls=DjangoJSONEncoder))
    item, created = OutboxItem.objects.get_or_create(
        key=key, defaults={"action": action, "payload": payload, "group": group}
    )
    if not created and (item.action, item.payload) != (action, payload):
        raise Conflict("outbox_key_reused", "This key was already used for another change.")
    return item


def queue_product_terms(values: dict) -> OutboxItem:
    number = OutboxItem.objects.filter(action=PRODUCT_TERMS).count() + 1
    return enqueue(
        PRODUCT_TERMS,
        asdict(product_terms(values)),
        key=f"product-terms-{number}",
        group="loan_product",
    )


def queue_escrow_move(
    kind: str, *, account: str, amount: Decimal, on: date, reference: str
) -> OutboxItem:
    """Record money that the bank confirmed. `reference` is the id of our money record."""
    if kind not in (ESCROW_DEPOSIT, ESCROW_WITHDRAWAL) or account not in ESCROW_ACCOUNTS:
        raise ValueError(f"Unknown escrow move: {kind} {account}")
    if amount <= 0 or amount != round(amount, 2):
        raise DomainError("invalid_amount", "The amount must be above 0, with at most 2 decimals.")
    payload = {"account": account, "amount": amount, "date": on, "reference": reference}
    # One account's moves keep their order, or a withdrawal could arrive before its deposit.
    return enqueue(kind, payload, key=reference, group=account)


def queue_loan(
    reference: str, *, user_id: int, amount: Decimal, rate_pct: Decimal, months: int, on: date
):
    """The borrower was paid: open the loan in Mifos. `reference` is the id of our loan."""
    create = {
        "loan": reference,
        "customer": f"user-{user_id}",
        "amount": amount,
        "rate_pct": rate_pct,
        "months": months,
        "date": on,
    }
    # In the borrower's group, so Mifos knows the customer first.
    group = _customer_group(user_id)
    enqueue(LOAN_CREATE, create, key=f"{reference}-c", group=group)
    for action, letter in ((LOAN_APPROVE, "a"), (LOAN_DISBURSE, "d")):
        payload = {"loan": reference, "date": on}
        enqueue(action, payload, key=f"{reference}-{letter}", group=group)


def queue_repayment(
    reference: str,
    *,
    user_id: int,
    amount: Decimal,
    on: date,
    move: str,
    closes_early: bool,
    was_written_off: bool,
):
    """The borrower paid the next instalment, or everything that was left. `move` is the id of our
    money record, `on` the day of the amount."""
    payload = {"loan": reference, "amount": amount, "date": on, "reference": move}
    action = LOAN_PAY_OFF if closes_early else LOAN_RECOVER if was_written_off else LOAN_REPAY
    enqueue(action, payload, key=f"{move}-l", group=_customer_group(user_id))


def queue_write_off(reference: str, *, user_id: int, on: date):
    """Two staff members gave the loan up. In Mifos too, and after everything that was paid."""
    payload = {"loan": reference, "date": on, "reference": reference}
    enqueue(LOAN_WRITE_OFF, payload, key=f"{reference}-w", group=_customer_group(user_id))


def loan_is_up_to_date(user_id: int) -> bool:
    """Mifos has everything we know about the loans of this borrower."""
    return not unsent_in_group(_customer_group(user_id))


def loan_was_sent(reference: str) -> bool:
    """All three steps of `queue_loan` have arrived in Mifos."""
    return OutboxItem.objects.filter(key=f"{reference}-d", status=OutboxItem.Status.SENT).exists()


def stuck_items(longest: timedelta) -> list[OutboxItem]:
    """Changes that Mifos refused, or that wait for longer than this."""
    old = Q(status=OutboxItem.Status.WAITING, created_at__lt=timezone.now() - longest)
    return list(OutboxItem.objects.filter(Q(status=OutboxItem.Status.REFUSED) | old).order_by("pk"))


def refused_count() -> int:
    return OutboxItem.objects.filter(status=OutboxItem.Status.REFUSED).count()


def unsent_in_group(group: str) -> int:
    return OutboxItem.objects.filter(group=group).exclude(status=OutboxItem.Status.SENT).count()


# --- Customers: an approved user is a client in Mifos ---
# The outbox holds only the user's number. Name and phone are looked up while sending.


def _customer_group(user_id: int) -> str:
    return f"user-{user_id}"


def _create_key(user_id: int) -> str:
    return f"customer-{settings.MIFOS_MODE}-{user_id}"


def _create_item(user_id: int) -> OutboxItem | None:
    return OutboxItem.objects.filter(key=_create_key(user_id)).first()


def _queue_customer(action: str, user_id: int, key: str) -> OutboxItem:
    return enqueue(action, {"user_id": user_id}, key=key, group=_customer_group(user_id))


def queue_customer(user_id: int) -> OutboxItem:
    """Call when a user is approved. A second call changes nothing."""
    return _queue_customer(CUSTOMER_CREATE, user_id, _create_key(user_id))


def queue_customer_update(user_id: int):
    """The name or phone changed. Does nothing for a user who never became a customer."""
    if _create_item(user_id):
        _queue_customer(CUSTOMER_UPDATE, user_id, uuid.uuid4().hex)


def queue_customer_close(user_id: int):
    """The user was deleted: wipe the name and phone in Mifos, and close the customer."""
    if not _create_item(user_id):
        return
    # A refused item would hold this one back for ever, and its error may name the user.
    OutboxItem.objects.filter(group=_customer_group(user_id)).exclude(
        status=OutboxItem.Status.SENT
    ).update(status=OutboxItem.Status.WAITING, next_try_at=timezone.now(), last_error="")
    _queue_customer(CUSTOMER_CLOSE, user_id, f"close-{_create_key(user_id)}")


def users_without_customer(user_ids) -> list[int]:
    """Those of `user_ids` for whom no customer was asked yet, in the Mifos in use now."""
    asked = set(OutboxItem.objects.filter(action=CUSTOMER_CREATE).values_list("key", flat=True))
    return [user_id for user_id in user_ids if _create_key(user_id) not in asked]


def customer_state(user_id: int) -> dict:
    """For the user's page: the number in Mifos, or how far the request is."""
    customer = MifosCustomer.objects.filter(user_id=user_id, mode=settings.MIFOS_MODE).first()
    item = _create_item(user_id)
    return {
        "client_id": customer.client_id if customer else None,
        "status": item.status if item else "",
        "is_mock": settings.MIFOS_MODE == "mock",
    }


def _customer_details(user_id: int) -> dict | None:
    """What Mifos needs to know, and nothing more. None when the user was deleted."""
    user = (
        get_user_model()
        .objects.select_related("registration__personal")
        .filter(pk=user_id, registration__personal__isnull=False)
        .first()
    )
    if user is None:
        return None
    return {"name": user.registration.personal.full_name, "phone": user.username}


# --- Outbox: sending ---


def _due(now):
    """Waiting items whose pause is over and that no earlier item of their group holds back."""
    earlier = OutboxItem.objects.filter(group=OuterRef("group"), pk__lt=OuterRef("pk")).exclude(
        status=OutboxItem.Status.SENT
    )
    return (
        OutboxItem.objects.filter(status=OutboxItem.Status.WAITING, next_try_at__lte=now)
        .filter(Q(group="") | ~Exists(earlier))
        .order_by("pk")
    )


def _pause(attempts: int) -> timedelta:
    # The limit on the power only stops the number from growing without end.
    return min(FIRST_PAUSE * 2 ** min(attempts - 1, 20), LONGEST_PAUSE)


def _apply(item: OutboxItem) -> dict:
    """Send one item, with the user's name and phone added when it is about a customer."""
    payload, details = item.payload, {}
    if item.action in (CUSTOMER_CREATE, CUSTOMER_UPDATE, CUSTOMER_CLOSE):
        payload = {"customer": f"user-{payload['user_id']}"}
        if item.action != CUSTOMER_CLOSE:
            details = _customer_details(item.payload["user_id"])
            if details is None:
                return {"skipped": "The user was deleted."}
    try:
        return _apply_once(item, payload | details)
    except (MifosUnavailable, MifosRefused) as error:
        # Mifos repeats what we sent. Our record of the problem may not hold personal details.
        for name, value in details.items():
            error.message = error.message.replace(value, f"({name})")
        raise


def _apply_once(item: OutboxItem, payload: dict) -> dict:
    client = get_client()
    try:
        return client.apply(item.action, payload, key=item.wire_key)
    except MifosRefused as error:
        if not error.replayed:
            raise
    # Mifos repeated an old "no", which proves that key saved nothing. Ask anew.
    item.round += 1
    return client.apply(item.action, payload, key=item.wire_key)


def _save_customer(item: OutboxItem):
    user_id = item.payload["user_id"]
    if "clientId" in item.result and get_user_model().objects.filter(pk=user_id).exists():
        MifosCustomer.objects.update_or_create(
            user_id=user_id,
            mode=settings.MIFOS_MODE,
            defaults={"client_id": item.result["clientId"]},
        )


@transaction.atomic
def _send_next() -> OutboxItem | None:
    """Send one item. The row stays locked, so two senders never send the same one."""
    item = _due(timezone.now()).select_for_update(skip_locked=True).first()
    if item is None:
        return None
    item.attempts += 1
    try:
        item.result = _apply(item)
    except MifosUnavailable as error:
        item.last_error = error.message[:500]
        item.next_try_at = timezone.now() + _pause(item.attempts)
    except MifosRefused as error:
        item.status = OutboxItem.Status.REFUSED
        item.last_error = error.message[:500]
    else:
        item.status = OutboxItem.Status.SENT
        item.sent_at = timezone.now()
        item.last_error = ""
        if item.action == CUSTOMER_CREATE:
            _save_customer(item)
    item.save()
    return item


def send_outbox() -> list[OutboxItem]:
    """Send what is due. Stops when Mifos does not answer: the rest would wait in vain."""
    tried = []
    while item := _send_next():
        tried.append(item)
        if item.status == OutboxItem.Status.WAITING:
            break
    return tried


@transaction.atomic
def retry(pk: int, *, actor) -> OutboxItem:
    """Staff press "Try again": the item goes back in line and is due now."""
    item = OutboxItem.objects.select_for_update().filter(pk=pk).first()
    if item is None or item.status == OutboxItem.Status.SENT:
        raise DomainError("nothing_to_retry", "This change has already been sent.")
    old = item.status
    item.status = OutboxItem.Status.WAITING
    item.next_try_at = timezone.now()
    item.save()
    record(actor, "outbox.retried", f"Outbox item {item.pk}", old=old, new=item.status)
    return item


def retry_unsent():
    """Every unsent item is due now. For "Reset demo", when the failures are switched off."""
    OutboxItem.objects.exclude(status=OutboxItem.Status.SENT).update(
        status=OutboxItem.Status.WAITING, next_try_at=timezone.now(), last_error=""
    )


# --- Outbox: looking ---


def outbox_overview() -> dict:
    items = OutboxItem.objects
    return {
        "waiting": items.filter(status=OutboxItem.Status.WAITING).count(),
        "refused": items.filter(status=OutboxItem.Status.REFUSED).count(),
        "unsent": items.exclude(status=OutboxItem.Status.SENT).order_by("pk"),
        "recent": items.filter(status=OutboxItem.Status.SENT).order_by("-sent_at", "-pk")[:10],
        "sender_silent": _due(timezone.now() - SENDER_SILENT_AFTER).exists(),
        "mode": settings.MIFOS_MODE,
    }


# --- Checks of a person, only with their consent ---


def give_consent(user, service: Service, purpose: str) -> Consent:
    """Save what the user agreed to. Each check needs its own."""
    return Consent.objects.create(user=user, service=service, purpose=purpose)


def _check(service: Service, user, consent: Consent, ask):
    """Ask the service and record how it ended.

    Do not call this inside a transaction that may be undone: the record would vanish too.
    """
    if consent.user_id != user.pk or consent.service != service:
        raise DomainError("consent_required", "The user has not agreed to this check.")
    outcome = "no_reply"
    try:
        answer = ask(get_service(service), Person(user.pk, user.username))
        outcome = answer.value if isinstance(answer, IdResult) else "answered"
    finally:
        ServiceCall.objects.create(user=user, consent=consent, service=service, outcome=outcome)
    return answer


def check_national_id(
    user, *, consent: Consent, number: str, full_name: str, date_of_birth: date
) -> IdResult:
    details = {"number": number, "full_name": full_name, "date_of_birth": date_of_birth}
    return _check(Service.NATIONAL_ID, user, consent, lambda s, who: s.check(who, **details))


def check_bureau(user, *, consent: Consent) -> BureauReport:
    return _check(Service.BUREAU, user, consent, lambda s, who: s.report(who))


def check_income(user, *, consent: Consent) -> IncomeReport:
    return _check(Service.INCOME, user, consent, lambda s, who: s.report(who))


def check_bank_account(user, *, consent: Consent) -> BankReport:
    return _check(Service.BANK, user, consent, lambda s, who: s.report(who))


def owns_account(user, *, consent: Consent, provider: str, number: str, holder: str) -> bool:
    """Whether this bank account is in the name of `holder`."""
    account = {"provider": provider, "number": number, "holder": holder}
    return _check(Service.BANK, user, consent, lambda s, who: s.owns(who, **account))


def demo_reports(user) -> tuple[BureauReport, IncomeReport, BankReport]:
    """What the mocks say about a demo person, for "Try a person".

    Asks for no consent and records nothing, so it refuses anyone who is not invented.
    """
    if settings.OUTSIDE_MODE != "mock" or not MockPerson.objects.filter(user=user).exists():
        raise DomainError("demo_only", "This works only for demo people.")
    who = Person(user.pk, user.username)
    services = [Service.BUREAU, Service.INCOME, Service.BANK]
    return tuple(get_service(service).report(who) for service in services)


def other_accounts_on_phone(user) -> int | None:
    """Other accounts used on the same phone. Known only for demo people: the app does not
    collect anything that identifies a phone."""
    known = (
        MockPerson.objects.filter(user=user).first() if settings.OUTSIDE_MODE == "mock" else None
    )
    return known.world["device"]["other_accounts"] if known else None


# --- Other outside services ---


def read_id_number(user) -> str:
    return get_service(Service.NATIONAL_ID).read_number(Person(user.pk, user.username))


def send_code(phone: str, lifetime: timedelta) -> SentCode:
    return get_service(Service.SMS).send_code(phone, lifetime)


def bank_account(user) -> str:
    """How the mock bank names a user's money, whichever account they added. A live bank needs the
    number of the payment account instead."""
    return f"user-{user.pk}"


def request_payment(service: Service, *, key: str, payer: str, payee: str, amount: Decimal):
    """Ask the bank or wallet to pay. Whether it worked comes later: `payment_messages`."""
    get_service(service).pay(key=key, payer=payer, payee=payee, amount=amount)


@transaction.atomic
def payment_messages(service: Service) -> list[PaymentMessage]:
    """New messages. Act on them in the same transaction, and only once for each key."""
    return get_service(service).messages()
