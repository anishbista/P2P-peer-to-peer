"""The agreement of a full loan: one PDF, and a signature of everyone. docs/LOS.md.

Funding starts only when everyone has signed and the file is still the one they signed.
"""

import hashlib
import hmac
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from django.core.files.base import ContentFile
from django.db import connection, transaction
from django.db.models import F, Q
from django.utils import timezone

from cde.engine import rupees
from core.clock import today
from core.exceptions import Conflict, DomainError
from core.services import platform_settings, record
from integrations import services as integrations
from integrations.mifos.interface import MifosRefused, MifosUnavailable, Schedule
from los import services as los
from los.models import BorrowRequest
from market.services import active_pledges
from notify import services as notify
from payment_accounts import services as payment_accounts
from registration import services as registration

from .models import Agreement, Signature
from .pdf import make_pdf

Borrow = BorrowRequest.Status
NO_MIFOS = (MifosUnavailable, MifosRefused)


# --- What happens to a borrow request ---


def follow(request: BorrowRequest):
    """Runs after every move of a borrow request, in the same transaction."""
    if request.status == Borrow.SIGNING:
        _open(request)
    elif request.status == Borrow.FUNDING:
        _check_complete(request)


def _open(request: BorrowRequest):
    days = platform_settings()["signing_days"]
    agreement, is_new = Agreement.objects.get_or_create(
        request=request, defaults={"sign_until": today() + timedelta(days=days)}
    )
    if not is_new:
        return
    pledges = sorted(active_pledges(request.listing), key=lambda pledge: pledge.created_at)
    Signature.objects.bulk_create(
        [
            Signature(agreement=agreement, signer=request.user, number=0),
            *(
                Signature(agreement=agreement, signer=pledge.lender, number=number, pledge=pledge)
                for number, pledge in enumerate(pledges, start=1)
            ),
        ]
    )
    # Afterwards, so a pledge never waits for Mifos or fails because of it.
    transaction.on_commit(lambda: make_file(agreement), robust=True)


def _check_complete(request: BorrowRequest):
    """The lock in front of the money. Raising here undoes the move."""
    agreement = Agreement.objects.filter(request=request).first()
    if agreement is None or not agreement.fingerprint or _unsigned(agreement).exists():
        raise Conflict("signatures_missing", "Not everyone has signed the agreement yet.")
    others = agreement.signatures.exclude(fingerprint=agreement.fingerprint)
    if others.exists() or not is_intact(agreement):
        raise _changed()


def _unsigned(agreement: Agreement):
    return agreement.signatures.filter(signed_at=None)


# --- The file ---


def terms_of(agreement: Agreement, schedule: Schedule) -> dict:
    """Everything the PDF says about this loan. Nobody's full name, phone, address or ID."""
    request, limits = agreement.request, platform_settings()
    shares = [
        (signature.number, signature.pledge.amount)
        for signature in agreement.signatures.exclude(pledge=None).select_related("pledge")
    ]
    total = sum((amount for _, amount in shares), Decimal(0))
    if total != request.amount:
        raise ValueError(f"The shares of {agreement} do not add up to the loan.")
    return {
        "number": str(request.pk),
        "made_on": today(),
        "sign_until": agreement.sign_until,
        "borrower": request.user.registration.personal.first_name,
        "purpose": request.purpose,
        "amount": request.amount,
        "term_months": request.term_months,
        "rate_pct": request.rate_pct,
        "fee": request.fee,
        "shares": shares,
        "schedule": schedule,
        "total_to_pay": request.amount + schedule.total_interest,
        "default_after_days": limits["default_after_days_late"],
        "escrow_max_days": limits["escrow_max_days"],
    }


def make_file(agreement: Agreement) -> Agreement:
    """Make the PDF if there is none. Without an answer from Mifos it stays empty for now."""
    if agreement.fingerprint or agreement.request.status != Borrow.SIGNING:
        return agreement
    request = agreement.request
    try:
        schedule = integrations.preview_schedule(
            amount=request.amount, rate_pct=request.rate_pct, months=request.term_months
        )
    except NO_MIFOS:
        return agreement
    content = make_pdf(terms_of(agreement, schedule))
    with transaction.atomic():
        agreement = Agreement.objects.select_for_update().get(pk=agreement.pk)
        if not agreement.fingerprint:  # someone else can have made it in the meantime
            agreement.file.save("agreement.pdf", ContentFile(content), save=False)
            agreement.fingerprint = hashlib.sha256(content).hexdigest()
            agreement.made_on = today()
            agreement.save(update_fields=["file", "fingerprint", "made_on"])
            record(None, "agreement.made", str(agreement), new=agreement.fingerprint)
    return agreement


def read_file(agreement: Agreement) -> bytes | None:
    """The PDF, or None when it is missing or is not the file it was."""
    if not agreement.fingerprint:
        return None
    try:
        with agreement.file.open("rb") as file:
            content = file.read()
    except OSError:
        return None
    same = hmac.compare_digest(hashlib.sha256(content).hexdigest(), agreement.fingerprint)
    return content if same else None


def is_intact(agreement: Agreement) -> bool:
    return read_file(agreement) is not None


def _changed() -> DomainError:
    text = "The file is not the one that was made for this loan. Nobody can sign it."
    return Conflict("agreement_changed", text)


# --- Signing ---


@dataclass(frozen=True)
class View:
    """The agreement as one signer sees it."""

    agreement: Agreement
    mine: Signature
    signatures: list[Signature]
    # Why this person cannot sign now. None also when they have signed.
    problem: DomainError | None

    @property
    def can_sign(self) -> bool:
        return self.mine.signed_at is None and self.problem is None


def find_agreement(user, pk) -> Agreement | None:
    """Only for those who sign it."""
    return (
        Agreement.objects.filter(pk=pk, signatures__signer=user)
        .select_related("request__user__registration__personal")
        .first()
    )


def view_for(user, agreement: Agreement) -> View:
    agreement = make_file(agreement)
    signatures = list(agreement.signatures.select_related("pledge"))
    mine = next(signature for signature in signatures if signature.signer_id == user.pk)
    return View(agreement, mine, signatures, None if mine.signed_at else _problem(agreement))


def _problem(agreement: Agreement) -> DomainError | None:
    request = agreement.request
    is_open = request.status == Borrow.SIGNING and agreement.sign_until >= today()
    if not is_open or not request.user.is_active:
        return Conflict("signing_closed", "This agreement can no longer be signed.")
    if request.rate_pct > platform_settings()["max_rate_pct"]:
        text = "The interest of this loan is above the highest rate allowed today."
        return Conflict("rate_not_allowed", text)
    if not agreement.fingerprint:
        text = "The agreement is not ready yet. Try again in a moment."
        return Conflict("agreement_not_ready", text)
    return None if is_intact(agreement) else _changed()


def _purpose(signature: Signature) -> str:
    """A code works for one person and one agreement only."""
    return f"sign:{signature.pk}"


def _check_account(view):
    """People add their account when they first pay. A borrower without a fee pays nothing before
    the payout, so they need one to sign."""
    request = view.agreement.request
    if view.mine.pledge is None and not request.fee:
        payment_accounts.needed_from(request.user)


def ask_code(user, agreement: Agreement):
    view = view_for(user, agreement)
    if view.mine.signed_at:
        raise Conflict("already_signed", "You have already signed this agreement.")
    if view.problem:
        raise view.problem
    _check_account(view)
    purpose = _purpose(view.mine)
    # Someone who left the page and came back types the code they already have.
    if not registration.code_just_sent(user.username, purpose=purpose):
        registration.create_otp(user.username, purpose=purpose)


def sign(user, agreement: Agreement, *, code: str, fingerprint: str, has_read: bool) -> View:
    """The last signature moves the loan to funding.

    Repeating it after success changes nothing. Do not call it inside a transaction: wrong codes
    must be counted.
    """
    view = view_for(user, agreement)
    if view.mine.signed_at:
        return view
    if view.problem:
        raise view.problem
    _check_account(view)
    if not has_read:
        raise DomainError("agreement_not_read", "Read the agreement first.", field="has_read")
    if fingerprint != view.agreement.fingerprint:
        raise _changed()
    otp = registration.check_otp(user.username, code, purpose=_purpose(view.mine))
    with transaction.atomic():
        # Everyone who signs or ends this loan waits here for the others.
        request = los.locked(agreement.request)
        agreement = Agreement.objects.get(request=request)
        if problem := _problem(agreement):
            raise problem
        registration.consume_otp(otp)
        signature = agreement.signatures.get(signer=user)
        signature.signed_at, signature.signed_on = timezone.now(), today()
        signature.fingerprint = fingerprint
        signature.save(update_fields=["signed_at", "signed_on", "fingerprint"])
        record(user, "agreement.signed", str(agreement), new=fingerprint)
        if not _unsigned(agreement).exists():
            los.move(request, Borrow.FUNDING, note="Everyone signed")
            for signed in agreement.signatures.select_related("signer", "pledge"):
                _tell(signed, "signed")
    return view_for(user, find_agreement(user, agreement.pk))


def _tell(signature: Signature, what: str, **data):
    """To the borrower about their request, to a lender about their pledge."""
    pledge = signature.pledge
    kind = "pledge" if pledge else "borrow"
    amount = pledge.amount if pledge else signature.agreement.request.amount
    about_id = pledge.pk if pledge else signature.agreement.request_id
    notify.tell(
        signature.signer,
        f"{kind}_{what}",
        about=kind,
        about_id=about_id,
        amount=rupees(amount),
        **data,
    )


# --- Every day ---


def daily_work():
    """End what is over, and remind those who have not signed. Safe to run at any time."""
    los.close_expired()
    waiting = Agreement.objects.filter(request__status=Borrow.SIGNING)
    for agreement in waiting.filter(fingerprint="").select_related("request__user"):
        make_file(agreement)
    _remind()


@transaction.atomic
def _remind():
    """Once a day, from the day after the agreement was made."""
    now = today()
    late = (
        Signature.objects.select_for_update(skip_locked=True, of=("self",))
        .filter(
            Q(reminded_on=None) | Q(reminded_on__lt=now),
            signed_at=None,
            signer__is_active=True,
            agreement__request__status=Borrow.SIGNING,
            agreement__made_on__lt=now,
        )
        .annotate(until=F("agreement__sign_until"))
        .select_related("agreement__request", "signer", "pledge")
    )
    for signature in late:
        _tell(signature, "sign", until=str(signature.until))
        signature.reminded_on = now
        signature.save(update_fields=["reminded_on"])


# --- Staff ---


def agreement_of(request: BorrowRequest) -> dict | None:
    """For the page of a borrow request."""
    agreement = Agreement.objects.filter(request=request).first()
    if agreement is None:
        return None
    signatures = agreement.signatures.select_related("signer__registration__personal", "pledge")
    return {
        "agreement": agreement,
        "signatures": signatures,
        "signed": sum(signature.signed_at is not None for signature in signatures),
        "is_intact": is_intact(agreement),
    }


@transaction.atomic
def open_for_staff(pk, *, actor) -> bytes | None:
    """Writes down who opened the file, every time. Also a changed file is not served."""
    agreement = Agreement.objects.filter(pk=pk).first()
    content = read_file(agreement) if agreement else None
    if content is not None:
        record(actor, "agreement.file_opened", str(agreement))
    return content


# --- Reset demo ---


def forget_agreements(users):
    """For "Reset demo" only, before the pledges go. The database refuses this delete without the
    switch."""
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL p2p.demo_reset = 'on'")
        theirs = Agreement.objects.filter(signatures__signer__in=users).values_list("pk", flat=True)
        theirs = list(theirs.distinct())
        Signature.objects.filter(agreement__in=theirs).delete()
        Agreement.objects.filter(pk__in=theirs).delete()
        cursor.execute("SET LOCAL p2p.demo_reset = 'off'")
