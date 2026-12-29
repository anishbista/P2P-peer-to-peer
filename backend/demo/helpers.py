"""Demo people who act by themselves, so one person with one phone can show the whole platform.

They use the same functions as the app, one after the other, so no rule is skipped. As in
`services.py`, nothing here works on a real platform.
"""

from dataclasses import dataclass
from decimal import Decimal

from agreements import services as agreements
from agreements.models import Agreement
from core.exceptions import Conflict, DomainError
from core.models import AuditLog
from core.services import record
from integrations import services as integrations
from integrations.models import MockPerson
from integrations.outside.mocks import CODE
from los import services as los
from los.models import BorrowRequest
from market import services as market
from market.models import Listing
from money import services as money
from money.models import MoneyMove
from registration.models import OtpRequest

from .people import seed_row
from .services import _not_while_making, _only_in_demo, add_account

Status = BorrowRequest.Status
MAYA = "DEMO-B06"
# The lenders of the seed file whose whole story is "normal lender". Never Prakash (DEMO-L01): the
# person who gives the demo plays him, and Sita's loan needs exactly him and these seven.
LENDERS = [f"DEMO-L{number:02d}" for number in range(6, 13)]
# Stages in which other people are waited for.
WAITING = [Status.LISTED, Status.SIGNING, Status.FUNDING]


@dataclass
class Done:
    """What the helpers did with one click."""

    pledged: int = 0
    signed: int = 0
    sent: int = 0

    def __str__(self):
        parts = [
            (self.pledged, "pledged"),
            (self.signed, "signed the agreement"),
            (self.sent, "sent their money"),
        ]
        said = [f"{count} {what}" for count, what in parts if count]
        return f"The other lenders: {', '.join(said)}." if said else ""


def _person(code: str):
    found = MockPerson.objects.filter(code=code, user__registration__isnull=False)
    person = found.select_related("user").first()
    if person is None:
        raise DomainError("demo_missing", 'There are no demo people. "Reset demo" adds them.')
    return person.user


# --- One step of one person ---


def _pledge(lender, code: str, listing: Listing) -> bool:
    """As much as they may, after making their lend request if they have none."""
    if not market.open_lend_requests(lender):
        plan = seed_row(code)["lend_request"]
        los.ask_to_lend(lender, **plan | {"amount": Decimal(plan["amount"])}, consent=True)
    offer = market.offer_for(lender, listing)
    if offer.problem:
        return False  # they are in it already, it is full, or it does not fit them
    market.pledge(lender, listing, amount=offer.highest, accepts_risk=True)
    return True


def _sign(user, agreement: Agreement) -> bool:
    if not agreement.signatures.filter(signer=user, signed_at=None).exists():
        return False
    # Real people wait a minute between two codes. Used ones of a helper need not hold them up.
    OtpRequest.objects.filter(phone=user.username).exclude(consumed_at=None).delete()
    agreements.ask_code(user, agreement)
    agreement.refresh_from_db()  # the file may have been made just now
    agreements.sign(user, agreement, code=CODE, fingerprint=agreement.fingerprint, has_read=True)
    return True


def _send(lender, request: BorrowRequest) -> bool:
    share = MoneyMove.objects.filter(
        request=request, person=lender, kind=MoneyMove.Kind.SHARE, status=MoneyMove.Status.DUE
    ).first()
    if share is None:
        return False
    add_account(lender)
    money.send(share, actor=lender)
    return True


# --- The two buttons ---


def _lenders_act(request: BorrowRequest) -> Done:
    """One step of every helper for one loan: what fits the stage it is in now."""
    done, stage = Done(), request.status
    for code in LENDERS:
        lender = _person(code)
        if stage == Status.LISTED:
            done.pledged += _pledge(lender, code, Listing.objects.get(request=request))
        elif stage == Status.SIGNING:
            done.signed += _sign(lender, Agreement.objects.get(request=request))
        elif stage == Status.FUNDING:
            done.sent += _send(lender, request)
    return done


def let_lenders_act(*, actor) -> Done:
    """The next step of the seven helpers, for every loan of a demo borrower that waits for
    lenders. Not in one transaction: signing counts wrong codes, and the bank answers in between."""
    _only_in_demo()
    _not_while_making()
    total = Done()
    waiting = BorrowRequest.objects.filter(
        user__mock_person__isnull=False, status__in=WAITING
    ).order_by("created_at")
    for request in waiting:
        done = _lenders_act(request)
        total.pledged += done.pledged
        total.signed += done.signed
        total.sent += done.sent
    if not str(total):
        text = "The other lenders have nothing to do now. Someone else has the next step."
        raise Conflict("nothing_to_do", text)
    _finish_payout()
    record(actor, "demo.helpers", "Demo lenders", note=str(total))
    return total


def _stuck() -> Conflict:
    return Conflict("demo_stuck", "Maya's loan does not go on. Is a failure switched on below?")


def prepare_maya(*, actor):
    """Bring Maya's loan to "Paid out", with four of the helpers. Continues where it stopped."""
    _only_in_demo()
    _not_while_making()
    maya, row = _person(MAYA), seed_row(MAYA)["application"]
    request = BorrowRequest.objects.filter(user=maya).order_by("-created_at").first()
    if request and request.status == Status.SUBMITTED:
        request = los.finish_checks(request)  # a service did not answer before
    if request and request.status == Status.PAID_OUT:
        raise Conflict("nothing_to_do", "Maya's loan is paid out already.")
    if request is None or request.status not in (*WAITING, Status.SUBMITTED):
        amount = Decimal(row["amount"])
        request = los.ask_to_borrow(maya, **row | {"amount": amount}, consent=True)
    if request.status not in WAITING:
        text = f"Maya's request is {request.get_status_display()}, so it cannot go on by itself."
        raise Conflict("not_approved", f"{text} Look at it under Requests, or reset the demo.")
    while request.status in WAITING:
        before = (request.status, AuditLog.objects.count())
        if request.status == Status.SIGNING:
            _sign(maya, Agreement.objects.get(request=request))
        fees = MoneyMove.objects.filter(request=request, kind=MoneyMove.Kind.FEE)
        if fee := fees.filter(status=MoneyMove.Status.DUE).first():
            add_account(maya)
            money.send(fee, actor=maya)
            money.work()
            fee.refresh_from_db()
            if fee.status == MoneyMove.Status.FAILED:
                raise _stuck()  # or she would try again for ever
        _lenders_act(request)
        money.work()
        request.refresh_from_db()
        if (request.status, AuditLog.objects.count()) == before:
            raise _stuck()
    if request.status != Status.PAID_OUT:
        text = f"Maya's loan ended as {request.get_status_display()}. Reset the demo to try again."
        raise Conflict("demo_stuck", text)
    _finish_payout()
    record(actor, "demo.helpers", "Maya's loan", note="Brought to the payout")


def _finish_payout():
    """The payment table of a new loan comes from Mifos. Do not wait for the background program."""
    money.work()
    integrations.send_outbox()
    money.daily_work()
