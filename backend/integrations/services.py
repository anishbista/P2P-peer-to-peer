"""Mifos and its outbox. Pages, commands and later steps all call these functions."""

import json
from dataclasses import asdict
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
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
from .models import OutboxItem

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
    client = get_client()
    try:
        return client.apply(item.action, item.payload, key=item.wire_key)
    except MifosRefused as error:
        if not error.replayed:
            raise
    # Mifos repeated an old "no", which proves that key saved nothing. Ask anew.
    item.round += 1
    return client.apply(item.action, item.payload, key=item.wire_key)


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
