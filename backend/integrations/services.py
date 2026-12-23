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
    PRODUCT_TERMS,
    MifosRefused,
    MifosStatus,
    MifosUnavailable,
    ProductTerms,
    Schedule,
    SetupItem,
)
from .models import MifosCustomer, OutboxItem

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


def setup_mifos() -> list[SetupItem]:
    return get_client().setup(product_terms(platform_settings()))


def preview_schedule(
    *, amount: Decimal, rate_pct: Decimal, months: int, start: date | None = None
) -> Schedule:
    """Mifos works out the schedule. Nothing is saved."""
    return get_client().preview_schedule(
        amount=amount, rate_pct=rate_pct, months=months, start=start or today()
    )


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
