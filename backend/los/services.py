"""The LOS: takes borrow and lend requests from the first tap to the next stage. docs/LOS.md.

It never scores anyone (the CDE does) and Mifos works out every instalment.
"""

from dataclasses import dataclass
from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.contrib.auth import get_user_model
from django.db import connection, transaction
from django.db.models import Q, Sum

from cde import services as cde
from cde.engine import FAILED, plain
from cde.models import Decision
from core.clock import today
from core.exceptions import Conflict, DomainError, NotAllowed
from core.models import Role
from core.services import actor_name, platform_settings, record, roles_of
from core.setting_fields import GRADES
from integrations import services as integrations
from integrations.mifos.interface import MifosRefused, MifosUnavailable, Schedule
from integrations.outside.interface import Service, ServiceUnavailable
from registration import services as registration
from registration.models import Application

from .models import BorrowRequest, LendRequest, StatusChange

ALWAYS = "ALWAYS"
NAME_MATCH_NEEDED = 90  # percent; docs/LOS.md, check L4
BORROW_CHECKS = (Service.BUREAU, Service.INCOME, Service.BANK)
NO_ANSWER = (ServiceUnavailable, MifosUnavailable, MifosRefused)

Borrow, Lend = BorrowRequest.Status, LendRequest.Status
# Still on its way, so it counts towards the person's limits.
OPEN_BORROW = [
    Borrow.SUBMITTED,
    Borrow.IN_REVIEW,
    Borrow.NEEDS_INFO,
    Borrow.LISTED,
    Borrow.SIGNING,
    Borrow.FUNDING,
]
OPEN_LEND = [Lend.SUBMITTED, Lend.IN_REVIEW, Lend.NEEDS_INFO, Lend.OPEN]


# --- Every status change ---


def _write_history(request, old: str, *, actor, note: str):
    link = "borrow_request" if isinstance(request, BorrowRequest) else "lend_request"
    StatusChange.objects.create(
        **{link: request},
        old=old,
        new=request.status,
        actor_id=getattr(actor, "pk", None),
        actor=actor_name(actor),
        note=note[:500],
    )
    action = "borrow.status" if link == "borrow_request" else "lend.status"
    record(actor, action, str(request), old=old or None, new=str(request.status), note=note)


@transaction.atomic
def move(request, new: str, *, actor=None, note: str = "", **changes):
    """The only way a request gets another status. `changes` are saved together with it.

    No actor: the platform did it. Never put personal details in `note`: it cannot be deleted.
    """
    Model = type(request)
    now = Model.objects.select_for_update().values_list("status", flat=True).get(pk=request.pk)
    if new not in Model.MOVES.get(now, set()):
        raise Conflict("move_not_allowed", "This request can no longer be changed like that.")
    request.status = new
    for name, value in changes.items():
        setattr(request, name, value)
    request.save(update_fields=["status", *changes])
    _write_history(request, now, actor=actor, note=note)


# --- Who may ask ---


def _one_at_a_time(user):
    """Two requests of one person wait for each other, so together they cannot break a limit."""
    get_user_model().objects.select_for_update().get(pk=user.pk)


def _check_person(user, role: Role):
    application = registration.get_application(user)
    if application.status != Application.Status.APPROVED:
        raise NotAllowed("not_approved", "Your application has not been approved yet.")
    if role.value not in roles_of(user):
        raise NotAllowed("role_missing", f"Your account is not set up as a {role.value.lower()}.")


def _check_months(months: int, limits: dict, field: str):
    low, high = limits["min_term_months"], limits["max_term_months"]
    if not low <= months <= high:
        raise DomainError(
            "term_not_allowed", f"Choose between {low} and {high} months.", field=field
        )


def _check_consent(consent: bool, text: str):
    if not consent:
        raise DomainError("consent_required", text, field="consent")


# --- Borrow requests ---


def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), ROUND_HALF_UP)


def _open_borrow(user, *, besides=None):
    requests = BorrowRequest.objects.filter(user=user, status__in=OPEN_BORROW)
    return requests.exclude(pk=besides.pk) if besides else requests


def _open_totals(user, *, besides=None) -> cde.OpenHere:
    totals = _open_borrow(user, besides=besides).aggregate(
        amount=Sum("amount"), monthly=Sum("monthly_amount")
    )
    return cde.OpenHere(
        amount=totals["amount"] or Decimal(0), monthly=totals["monthly"] or Decimal(0)
    )


@dataclass(frozen=True)
class BorrowLimits:
    min_amount: Decimal
    max_amount: Decimal  # what this person can still ask for
    min_term_months: int
    max_term_months: int
    fee_pct: Decimal
    max_rate_pct: Decimal
    can_ask: bool


def borrow_limits(user) -> BorrowLimits:
    _check_person(user, Role.BORROWER)
    limits = platform_settings()
    cap = cde.borrower_cap(user, limits) - cde.owed_here(user) - _open_totals(user).amount
    return BorrowLimits(
        min_amount=limits["min_loan_amount"],
        max_amount=max(cap, Decimal(0)),
        min_term_months=limits["min_term_months"],
        max_term_months=limits["max_term_months"],
        fee_pct=limits["platform_fee_pct"],
        max_rate_pct=limits["max_rate_pct"],
        can_ask=_open_borrow(user).count() < limits["max_open_borrow_requests"],
    )


def _check_borrow(user, amount: Decimal, term_months: int) -> dict:
    """Every limit that does not need a decision. Returns the settings in force."""
    mine, limits = borrow_limits(user), platform_settings()
    if not mine.can_ask:
        most = limits["max_open_borrow_requests"]
        raise Conflict(
            "too_many_requests",
            f"You can have {most} open borrow request{'s' if most > 1 else ''} at a time.",
        )
    if amount < mine.min_amount:
        text = f"The smallest loan is NPR {plain(mine.min_amount)}."
        raise DomainError("amount_too_low", text, field="amount")
    if amount > mine.max_amount:
        text = f"You can ask for at most NPR {plain(mine.max_amount)}."
        raise DomainError("amount_too_high", text, field="amount")
    _check_months(term_months, limits, "term_months")
    return limits


@dataclass(frozen=True)
class Preview:
    amount: Decimal
    term_months: int
    rate_pct: Decimal
    monthly_amount: Decimal
    total_interest: Decimal
    fee_pct: Decimal
    fee: Decimal
    schedule: Schedule


def _fee(amount: Decimal, limits: dict) -> Decimal:
    return _money(amount * limits["platform_fee_pct"] / 100)


def preview_borrow(user, *, amount: Decimal, term_months: int) -> Preview:
    """What the loan would cost at the highest rate. Saves nothing."""
    limits = _check_borrow(user, amount, term_months)
    rate = limits["max_rate_pct"]
    schedule = integrations.preview_schedule(amount=amount, rate_pct=rate, months=term_months)
    return Preview(
        amount=amount,
        term_months=term_months,
        rate_pct=rate,
        monthly_amount=schedule.monthly_amount,
        total_interest=schedule.total_interest,
        fee_pct=limits["platform_fee_pct"],
        fee=_fee(amount, limits),
        schedule=schedule,
    )


def ask_to_borrow(
    user, *, amount: Decimal, term_months: int, purpose: str, consent: bool
) -> BorrowRequest:
    """Save the request, check the borrower and move it to its next stage.

    When a check gets no answer the request stays SUBMITTED: see `finish_checks`.
    """
    _check_consent(consent, "Agree to the credit, income and bank check first.")
    purpose = " ".join(purpose.split())
    if not purpose:
        raise DomainError("invalid_input", "Say what the loan is for.", field="purpose")
    with transaction.atomic():
        _one_at_a_time(user)
        limits = _check_borrow(user, amount, term_months)
        request = BorrowRequest.objects.create(
            user=user,
            amount=amount,
            term_months=term_months,
            purpose=purpose,
            asked_on=today(),
            fee=_fee(amount, limits),
        )
        request.consents.set(_consents(user, BORROW_CHECKS, request))
        _write_history(request, "", actor=user, note="")
    return finish_checks(request)


def _consents(user, services, request) -> list:
    return [integrations.give_consent(user, s, f"To decide on {request}") for s in services]


def finish_checks(request):
    """Run the checks of a SUBMITTED request. Also for "Try again" after a service was down.

    Without an answer nothing is decided, so nobody is declined because of an outage. The error
    is not raised: the request and the record of the checks must be saved.
    """
    if request.status != "SUBMITTED":
        raise Conflict("move_not_allowed", "The checks of this request are already done.")
    try:
        if isinstance(request, BorrowRequest):
            _decide_borrow(request)
        else:
            _decide_lend(request)
    except NO_ANSWER:
        request.refresh_from_db()
    return request


def _terms(request: BorrowRequest, rate: Decimal) -> dict:
    schedule = integrations.preview_schedule(
        amount=request.amount, rate_pct=rate, months=request.term_months
    )
    return {
        "rate_pct": rate,
        "monthly_amount": schedule.monthly_amount,
        "total_interest": schedule.total_interest,
    }


def _rule_reasons(decision: Decision) -> list[dict]:
    """The decision's reasons with their numbers, so the app can say them in Nepali too."""
    rules = {rule["code"]: rule for rule in decision.rules if rule["outcome"] == FAILED}
    return [
        _reason(
            reason["code"],
            reason["text"],
            limits=[plain(item) for item in rules.get(reason["code"], {}).get("needed", [])],
            unknown=reason["code"] in rules and rules[reason["code"]]["value"] is None,
        )
        for reason in decision.reasons
    ]


def _reason(code: str, text: str, *, limits=(), unknown: bool = False) -> dict:
    return {"code": code, "text": text, "limits": list(limits), "unknown": unknown}


def _codes(reasons: list[dict]) -> str:
    return ", ".join(reason["code"] for reason in reasons)


STAFF_ALWAYS = ("ALWAYS", "Our team checks every request at the moment.")


def _decide_borrow(request: BorrowRequest):
    user = request.user
    consents = {consent.service: consent for consent in request.consents.all()}
    decision = cde.decide_for(
        user,
        amount=request.amount,
        term_months=request.term_months,
        consents=consents,
        open_here=_open_totals(user, besides=request),
    )
    reasons = _rule_reasons(decision)
    limits = platform_settings()
    approved = decision.result == Decision.Result.APPROVE
    if approved:
        largest = limits["auto_approve_borrow_up_to"]
        if request.amount > largest:
            text = f"Our team checks every request above NPR {plain(largest)}."
            reasons.append(_reason("AMOUNT", text, limits=[plain(largest)]))
        if limits["borrow_approval_mode"] == ALWAYS:
            reasons.append(_reason(*STAFF_ALWAYS))
    if decision.result == Decision.Result.DECLINE:
        status = Borrow.DECLINED
    else:
        status = Borrow.LISTED if approved and not reasons else Borrow.IN_REVIEW
    rate = decision.offered_rate_pct if approved else limits["max_rate_pct"]
    move(
        request,
        status,
        note=f"Decision {decision.pk}: {decision.result}. {_codes(reasons)}".strip(),
        decision=decision,
        reasons=reasons,
        **_terms(request, rate),
    )


# --- Lend requests ---


@dataclass(frozen=True)
class LendLimits:
    min_amount: Decimal
    max_amount: Decimal  # what this person can still offer
    min_term_months: int
    max_term_months: int
    open_days: int


def _lent_already(user) -> Decimal:
    """Money in running loans. There are none yet: step 10 fills this in."""
    return Decimal(0)


def _offered(user, *, besides=None) -> Decimal:
    requests = LendRequest.objects.filter(user=user, status__in=OPEN_LEND)
    if besides:
        requests = requests.exclude(pk=besides.pk)
    return requests.aggregate(total=Sum("amount"))["total"] or Decimal(0)


def lend_limits(user) -> LendLimits:
    _check_person(user, Role.LENDER)
    close_expired()
    limits = platform_settings()
    left = limits["lender_cap_total"] - _lent_already(user) - _offered(user)
    return LendLimits(
        min_amount=limits["min_pledge"],
        max_amount=max(left, Decimal(0)),
        min_term_months=limits["min_term_months"],
        max_term_months=limits["max_term_months"],
        open_days=limits["lend_request_days"],
    )


def ask_to_lend(
    user, *, amount: Decimal, lowest_grade: str, longest_term_months: int, consent: bool
) -> LendRequest:
    """Save the plan and run the five checks. No money moves."""
    _check_consent(consent, "Agree to the check of your bank account first.")
    if lowest_grade not in GRADES:
        raise DomainError("invalid_input", "Choose one of the grades.", field="lowest_grade")
    with transaction.atomic():
        _one_at_a_time(user)
        mine, limits = lend_limits(user), platform_settings()
        if amount < mine.min_amount:
            text = f"The smallest amount is NPR {plain(mine.min_amount)}."
            raise DomainError("amount_too_low", text, field="amount")
        _check_months(longest_term_months, limits, "longest_term_months")
        # An amount over the total limit is saved, and check L2 declines it.
        request = LendRequest.objects.create(
            user=user,
            amount=amount,
            lowest_grade=lowest_grade,
            longest_term_months=longest_term_months,
            asked_on=today(),
        )
        request.consents.set(_consents(user, [Service.BANK], request))
        _write_history(request, "", actor=user, note="")
    return finish_checks(request)


def _lend_checks(request: LendRequest, limits: dict) -> list[tuple[bool, str, dict]]:
    """(passed, what a failure leads to, reason) of L1 to L5. All of them always run."""
    user = request.user
    bank = integrations.check_bank_account(user, consent=request.consents.get())
    others = integrations.other_accounts_on_phone(user)
    approved = registration.get_application(user).status == Application.Status.APPROVED
    total = _lent_already(user) + _offered(user, besides=request) + request.amount
    cap, alone = limits["lender_cap_total"], limits["auto_approve_lend_up_to"]
    return [
        (
            approved and user.is_active,
            "STOP",
            _reason("L1", "Your account is not approved or is blocked."),
        ),
        (
            total <= cap,
            "STOP",
            _reason(
                "L2",
                f"This would take you over the lending limit of NPR {plain(cap)}.",
                limits=[plain(cap)],
            ),
        ),
        (
            request.amount <= alone,
            "REVIEW",
            _reason(
                "L3",
                f"For more than NPR {plain(alone)} we ask where the money comes from.",
                limits=[plain(alone)],
            ),
        ),
        (
            bank.name_match_pct >= NAME_MATCH_NEEDED,
            "REVIEW",
            _reason("L4", "The name on your bank account does not match your ID closely enough."),
        ),
        # Unknown counts as passed, as in rule R18.
        (not others, "REVIEW", _reason("L5", "This phone is linked to another account.")),
    ]


def _decide_lend(request: LendRequest):
    limits = platform_settings()
    checks = _lend_checks(request, limits)
    reasons = [reason for passed, _, reason in checks if not passed]
    if any(not passed and effect == "STOP" for passed, effect, _ in checks):
        status = Lend.DECLINED
    else:
        if limits["lend_approval_mode"] == ALWAYS:
            reasons.append(_reason(*STAFF_ALWAYS))
        status = Lend.IN_REVIEW if reasons else Lend.OPEN
    changes = {}
    if status == Lend.OPEN:
        changes["open_until"] = today() + timedelta(days=limits["lend_request_days"])
    move(
        request,
        status,
        note=f"Checks failed: {_codes(reasons)}" if reasons else "All checks passed",
        checks=[
            {"code": reason["code"], "passed": passed, "effect": "" if passed else effect}
            for passed, effect, reason in checks
        ],
        reasons=reasons,
        **changes,
    )


def close_expired():
    """Lend requests whose last day is over. Runs when requests are read or the clock moves."""
    late = LendRequest.objects.filter(status=Lend.OPEN, open_until__lt=today())
    for request in late:
        move(request, Lend.EXPIRED, note="Its time is over")


# --- Reading and cancelling ---


def borrow_requests(user):
    return BorrowRequest.objects.filter(user=user).select_related("decision")


def lend_requests(user):
    close_expired()
    return LendRequest.objects.filter(user=user)


def cancel(request):
    """By the person who asked."""
    if "CANCELLED" not in type(request).MOVES.get(request.status, set()):
        raise Conflict("cannot_cancel", "This request can no longer be cancelled.")
    move(request, "CANCELLED", actor=request.user, note="Cancelled by the user")
    return request


def has_requests(user) -> bool:
    return (
        BorrowRequest.objects.filter(user=user).exists()
        or LendRequest.objects.filter(user=user).exists()
    )


def forget_requests(users):
    """For "Reset demo" only. The database refuses this delete without the switch."""
    with transaction.atomic(), connection.cursor() as cursor:
        cursor.execute("SET LOCAL p2p.demo_reset = 'on'")
        StatusChange.objects.filter(
            Q(borrow_request__user__in=users) | Q(lend_request__user__in=users)
        ).delete()
        BorrowRequest.objects.filter(user__in=users).delete()
        LendRequest.objects.filter(user__in=users).delete()
        cursor.execute("SET LOCAL p2p.demo_reset = 'off'")
