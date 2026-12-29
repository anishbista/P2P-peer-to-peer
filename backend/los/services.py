"""The LOS: takes borrow and lend requests from the first tap to the next stage. docs/LOS.md.

It never scores anyone (the CDE does) and Mifos works out every instalment.
"""

import re
from dataclasses import dataclass, replace
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from django.contrib.auth import get_user_model
from django.db import connection, transaction
from django.db.models import Count, Q, Sum, TextChoices
from PIL import Image

from cde import services as cde
from cde.engine import FAILED, NO_SCORE_GRADE, comfortable_monthly, plain, possible_limit, rupees
from cde.models import Decision
from cde.rules import FACTS
from core.clock import today
from core.exceptions import Conflict, DomainError, NotAllowed
from core.models import Role
from core.services import actor_name, platform_settings, record, roles_of
from core.setting_fields import GRADES
from integrations import services as integrations
from integrations.mifos.interface import MifosRefused, MifosUnavailable, Schedule
from integrations.outside.interface import Service, ServiceUnavailable
from loans.services import RUNNING
from market.models import Pledge
from money.models import LenderShare
from notify import services as notify
from registration import services as registration
from registration.models import Application

from .models import (
    BorrowRequest,
    LendRequest,
    LimitCheck,
    Question,
    RequestDocument,
    StatusChange,
)
from .signals import request_moved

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
    StatusChange.objects.create(
        **{f"{request.kind}_request": request},
        old=old,
        new=request.status,
        actor_id=getattr(actor, "pk", None),
        actor=actor_name(actor),
        note=note[:500],
    )
    action = f"{request.kind}.status"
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
    request_moved.send(Model, request=request, old=now)


# --- Who may ask ---


def one_at_a_time(user):
    """Two requests of one person wait for each other, so together they cannot break a limit."""
    # Not the strictest lock: saving something that points to this user need not wait.
    get_user_model().objects.select_for_update(no_key=True).get(pk=user.pk)


def check_person(user, role: Role):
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


# Seven digits or more, also with spaces or dashes between them, and also in Devanagari.
LONG_NUMBER = re.compile(r"\d(?:[\s.-]*\d){6,}")


def _check_purpose(purpose: str) -> str:
    """Lenders read this, so it must not lead them to the borrower."""
    purpose = " ".join(purpose.split())
    if not purpose:
        raise DomainError("invalid_input", "Say what the loan is for.", field="purpose")
    if LONG_NUMBER.search(purpose):
        text = "Lenders see this. Leave out phone and ID numbers."
        raise DomainError("purpose_number", text, field="purpose")
    return purpose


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
    check_person(user, Role.BORROWER)
    close_expired()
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
        text = f"The smallest loan is NPR {rupees(mine.min_amount)}."
        raise DomainError("amount_too_low", text, field="amount")
    if amount > mine.max_amount:
        text = f"You can ask for at most NPR {rupees(mine.max_amount)}."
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
    purpose = _check_purpose(purpose)
    with transaction.atomic():
        one_at_a_time(user)
        limits = _check_borrow(user, amount, term_months)
        request = BorrowRequest.objects.create(
            user=user,
            amount=amount,
            asked_amount=amount,
            term_months=term_months,
            purpose=purpose,
            asked_on=today(),
            fee=_fee(amount, limits),
        )
        request.consents.set(_consents(user, BORROW_CHECKS, f"To decide on {request}"))
        _write_history(request, "", actor=user, note="")
    return finish_checks(request)


def _consents(user, services, purpose: str) -> list:
    return [integrations.give_consent(user, service, purpose) for service in services]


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


def _borrow_decision(request: BorrowRequest) -> Decision:
    return cde.decide_for(
        request.user,
        amount=request.amount,
        term_months=request.term_months,
        consents={consent.service: consent for consent in request.consents.all()},
        open_here=_open_totals(request.user, besides=request),
    )


def _borrow_outcome(request: BorrowRequest, decision: Decision) -> tuple[str, str, dict]:
    """The next status by the table in docs/LOS.md, a note for the history, and what to save."""
    reasons = _rule_reasons(decision)
    limits = platform_settings()
    approved = decision.result == Decision.Result.APPROVE
    if approved:
        largest = limits["auto_approve_borrow_up_to"]
        if request.amount > largest:
            text = f"Our team checks every request above NPR {rupees(largest)}."
            reasons.append(_reason("AMOUNT", text, limits=[rupees(largest)]))
        if limits["borrow_approval_mode"] == ALWAYS:
            reasons.append(_reason(*STAFF_ALWAYS))
    if decision.result == Decision.Result.DECLINE:
        status = Borrow.DECLINED
    else:
        status = Borrow.LISTED if approved and not reasons else Borrow.IN_REVIEW
    rate = decision.offered_rate_pct if approved else limits["max_rate_pct"]
    note = f"Decision {decision.pk}: {decision.result}. {_codes(reasons)}".strip()
    return status, note, {"decision": decision, "reasons": reasons, **_terms(request, rate)}


def _decide_borrow(request: BorrowRequest):
    status, note, changes = _borrow_outcome(request, _borrow_decision(request))
    move(request, status, note=note, **changes)


# --- "Check my limit": how much could I borrow? ---

ESTIMATE_MONTHS = 12  # the length of loan the estimate is for, if the settings allow it


class LimitOutcome(TextChoices):
    READY = "READY"
    TEAM_CHECKS = "TEAM_CHECKS"
    NOT_NOW = "NOT_NOW"


OUTCOMES = {
    Decision.Result.APPROVE: LimitOutcome.READY,
    Decision.Result.REVIEW: LimitOutcome.TEAM_CHECKS,
    Decision.Result.DECLINE: LimitOutcome.NOT_NOW,
}


@dataclass(frozen=True)
class MyLimit:
    """What a borrower sees about themselves. An estimate: each request is still decided."""

    outcome: LimitOutcome
    min_amount: Decimal
    max_amount: Decimal | None
    term_months: int
    monthly_room: Decimal | None
    score: int | None
    best_score: int
    grade: str
    strengths: list[cde.Strength]
    reasons: list[dict]
    checked_on: date
    valid_until: date


def check_my_limit(user, *, consent: bool) -> MyLimit:
    """Run the credit rules for the smallest loan. No loan is asked for.

    When a service does not answer this raises, and nothing is saved but the consents and the
    record of the checks. Do not call it inside a transaction: see integrations._check.
    """
    _check_consent(consent, "Agree to the credit, income and bank check first.")
    check_person(user, Role.BORROWER)
    limits = platform_settings()
    months = min(max(ESTIMATE_MONTHS, limits["min_term_months"]), limits["max_term_months"])
    consents = _consents(user, BORROW_CHECKS, "To work out how much this person can borrow")
    decision = cde.decide_for(
        user,
        amount=limits["min_loan_amount"],
        term_months=months,
        consents={given.service: given for given in consents},
        open_here=_open_totals(user),
    )
    return _limit_from(LimitCheck.objects.create(user=user, decision=decision))


def my_limit(user) -> MyLimit | None:
    """The last check, with what the person owes here today. None: they have to check again."""
    check_person(user, Role.BORROWER)
    close_expired()
    last = LimitCheck.objects.filter(user=user).select_related("decision").first()
    limits = platform_settings()
    if (
        last is None
        or _out_of_date(last.decision, limits)
        or last.decision.amount != limits["min_loan_amount"]
    ):
        return None
    return _limit_from(last)


def _limit_from(check: LimitCheck) -> MyLimit:
    user, limits = check.user, platform_settings()
    open_here = _open_totals(user)
    now = cde.look_again(check.decision, open_here=open_here)
    outcome, reasons = OUTCOMES[now.result], _rule_reasons(now)
    if outcome == LimitOutcome.READY and limits["borrow_approval_mode"] == ALWAYS:
        outcome = LimitOutcome.TEAM_CHECKS
        reasons.append(_reason(*STAFF_ALWAYS))
    # The same number as after an approved request.
    most = now.approved_limit or possible_limit(now.facts, limits) or Decimal(0)
    if _has_no_history(now):
        starter = limits["starter_limit_no_history"]
        most = min(most, starter - cde.owed_here(user) - open_here.amount)
    if outcome == LimitOutcome.NOT_NOW or most < limits["min_loan_amount"]:
        most = None
    room = comfortable_monthly(now.facts, limits)
    return MyLimit(
        outcome=outcome,
        min_amount=limits["min_loan_amount"],
        max_amount=most,
        term_months=now.term_months,
        monthly_room=room if room is None else _money(room),
        score=now.facts["bureau.score"],
        best_score=FACTS["bureau.score"].high,
        grade=now.grade,
        strengths=cde.why_this_grade(now, without=cde.ABOUT_THE_LOAN),
        reasons=reasons,
        checked_on=check.decision.made_on,
        valid_until=check.decision.made_on + timedelta(days=int(limits["decision_valid_days"])),
    )


# --- Lend requests ---


@dataclass(frozen=True)
class LendLimits:
    min_amount: Decimal
    max_amount: Decimal  # what this person can still offer
    min_term_months: int
    max_term_months: int
    open_days: int


def lent_by(user, *, borrower=None) -> Decimal:
    """Money of a lender that is still in running loans, to everyone or to one borrower."""
    shares = LenderShare.objects.filter(lender=user, loan__status__in=RUNNING)
    if borrower:
        shares = shares.filter(loan__borrower=borrower)
    lent = shares.aggregate(total=Sum("amount"))["total"] or Decimal(0)
    return lent - (shares.aggregate(total=Sum("parts__principal"))["total"] or Decimal(0))


def _offered(user, *, besides=None) -> Decimal:
    """What a lender may still have to lend: open lend requests without the part that is lent
    already, and what is still pledged from requests that are over."""

    def total(items) -> Decimal:
        return items.aggregate(total=Sum("amount"))["total"] or Decimal(0)

    requests = LendRequest.objects.filter(user=user, status__in=OPEN_LEND)
    if besides:
        requests = requests.exclude(pk=besides.pk)
    pledges = Pledge.objects.filter(lender=user)
    lent = pledges.filter(status=Pledge.Status.LENT, lend_request__in=requests)
    promised = pledges.filter(status=Pledge.Status.ACTIVE).exclude(
        lend_request__status__in=OPEN_LEND
    )
    return total(requests) - total(lent) + total(promised)


def lend_limits(user) -> LendLimits:
    check_person(user, Role.LENDER)
    close_expired()
    limits = platform_settings()
    left = limits["lender_cap_total"] - lent_by(user) - _offered(user)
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
        one_at_a_time(user)
        mine, limits = lend_limits(user), platform_settings()
        if amount < mine.min_amount:
            text = f"The smallest amount is NPR {rupees(mine.min_amount)}."
            raise DomainError("amount_too_low", text, field="amount")
        _check_months(longest_term_months, limits, "longest_term_months")
        # An amount over the total limit is saved, and check L2 declines it.
        request = LendRequest.objects.create(
            user=user,
            amount=amount,
            asked_amount=amount,
            lowest_grade=lowest_grade,
            longest_term_months=longest_term_months,
            asked_on=today(),
        )
        request.consents.set(_consents(user, [Service.BANK], f"To decide on {request}"))
        _write_history(request, "", actor=user, note="")
    return finish_checks(request)


LEND_CHECKS = {
    "L1": "Approved and not blocked",
    "L2": "Within the total lending limit",
    "L3": "Small enough to pass without staff",
    "L4": "Bank account name matches the ID",
    "L5": "Phone not linked to another account",
}


def _lend_checks(request: LendRequest, limits: dict) -> list[tuple[bool, str, str, dict]]:
    """(passed, what a failure leads to, what we found, reason) of L1 to L5. All always run."""
    user = request.user
    bank = integrations.check_bank_account(user, consent=request.consents.get())
    others = integrations.other_accounts_on_phone(user)
    approved = registration.get_application(user).status == Application.Status.APPROVED
    total = lent_by(user) + _offered(user, besides=request) + request.amount
    cap, alone = limits["lender_cap_total"], limits["auto_approve_lend_up_to"]
    return [
        (
            approved and user.is_active,
            "STOP",
            "Yes" if approved and user.is_active else "No",
            _reason("L1", "Your account is not approved or is blocked."),
        ),
        (
            total <= cap,
            "STOP",
            f"NPR {rupees(total)} of at most NPR {rupees(cap)}",
            _reason(
                "L2",
                f"This would take you over the lending limit of NPR {rupees(cap)}.",
                limits=[rupees(cap)],
            ),
        ),
        (
            request.amount <= alone,
            "REVIEW",
            f"NPR {rupees(request.amount)}, without staff up to NPR {rupees(alone)}",
            _reason(
                "L3",
                f"For more than NPR {rupees(alone)} we ask where the money comes from.",
                limits=[rupees(alone)],
            ),
        ),
        (
            bank.name_match_pct >= NAME_MATCH_NEEDED,
            "REVIEW",
            f"{plain(bank.name_match_pct)}%, needs {NAME_MATCH_NEEDED}%",
            _reason("L4", "The name on your bank account does not match your ID closely enough."),
        ),
        # Unknown counts as passed, as in rule R18.
        (
            not others,
            "REVIEW",
            "Unknown" if others is None else f"{others} other accounts",
            _reason("L5", "This phone is linked to another account."),
        ),
    ]


def _open_until(limits: dict):
    return today() + timedelta(days=limits["lend_request_days"])


def _decide_lend(request: LendRequest):
    limits = platform_settings()
    checks = _lend_checks(request, limits)
    reasons = [reason for passed, _, _, reason in checks if not passed]
    if any(not passed and effect == "STOP" for passed, effect, _, _ in checks):
        status = Lend.DECLINED
    else:
        if limits["lend_approval_mode"] == ALWAYS:
            reasons.append(_reason(*STAFF_ALWAYS))
        status = Lend.IN_REVIEW if reasons else Lend.OPEN
    changes = {"open_until": _open_until(limits)} if status == Lend.OPEN else {}
    move(
        request,
        status,
        note=f"Checks failed: {_codes(reasons)}" if reasons else "All checks passed",
        checks=[
            {
                "code": reason["code"],
                "passed": passed,
                "effect": "" if passed else effect,
                "found": found,
            }
            for passed, effect, found, reason in checks
        ],
        reasons=reasons,
        **changes,
    )


@transaction.atomic
def close_expired():
    """Requests whose last day is over. Runs when requests are read or the clock moves."""
    over, unsigned = "Its time is over", "Not everyone signed in time"
    lends, borrows, now = LendRequest.objects, BorrowRequest.objects, today()
    for late, note in (
        (lends.filter(status=Lend.OPEN, open_until__lt=now), over),
        (borrows.filter(status=Borrow.LISTED, listing__open_until__lt=now), over),
        (borrows.filter(status=Borrow.SIGNING, agreement__sign_until__lt=now), unsigned),
    ):
        # Someone else is busy with a locked one, and closes it or uses it up.
        for request in late.select_for_update(skip_locked=True, of=("self",)).order_by("pk"):
            move(request, "EXPIRED", note=note)


# --- Questions from staff, answered by the user ---

MAX_FILES = 3
MAX_FILE_BYTES = 5 * 1024 * 1024


def locked(request):
    """The request as it is now. Others who want to change it wait until we are done."""
    return type(request).objects.select_for_update().get(pk=request.pk)


def _file_kind(upload) -> str:
    """By what is inside the file, not by its name."""
    if upload.size > MAX_FILE_BYTES:
        raise DomainError("file_too_large", "Each file must be 5 MB or smaller.", field="files")
    start = upload.read(5)
    upload.seek(0)
    if start == b"%PDF-":
        return RequestDocument.Kind.PDF
    try:
        image = Image.open(upload)
        image.verify()
        kind = image.format
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        kind = None
    upload.seek(0)
    if kind not in (RequestDocument.Kind.JPEG, RequestDocument.Kind.PNG):
        raise DomainError("file_type", "Add a PDF, JPEG or PNG file.", field="files")
    return kind


@transaction.atomic
def answer(request, *, text: str, files=()):
    """The user's answer, with up to three files. The request goes back to staff."""
    request = locked(request)
    if request.status != "NEEDS_INFO":
        raise Conflict("move_not_allowed", "There is no open question about this request.")
    text = text.strip()
    if not text:
        raise DomainError("invalid_input", "Type an answer.", field="text")
    if len(files) > MAX_FILES:
        raise DomainError("too_many_files", f"Add at most {MAX_FILES} files.", field="files")
    kinds = [_file_kind(file) for file in files]  # all of them, before the first is saved
    question = request.questions.filter(answered_on=None).last()
    question.answer = text
    question.answered_on = today()
    question.save(update_fields=["answer", "answered_on"])
    for file, kind in zip(files, kinds, strict=True):
        RequestDocument.objects.create(question=question, kind=kind, file=file)
    move(request, "IN_REVIEW", actor=request.user, note=f"Answered, files added: {len(files)}")
    return request


# --- Staff: only the requests that need a person ---

STARTER_RULE = "R12"  # too little credit history
NOT_ACCEPTED_GRADE = "D"  # docs/CDE_RULES.md
REASON_LENGTH = 400
MODELS = {Model.kind: Model for Model in (BorrowRequest, LendRequest)}


def waiting(status: str = "IN_REVIEW") -> list[tuple]:
    """(request, days since it was asked for), both kinds together, oldest first."""
    found = [
        request
        for Model in MODELS.values()
        for request in Model.objects.filter(status=status).select_related(
            "user__registration__personal"
        )
    ]
    now = today()
    return [
        (request, max((now - request.asked_on).days, 0))
        for request in sorted(found, key=lambda request: request.created_at)
    ]


def waiting_count() -> int:
    """How many requests wait for staff, for the number in the menu."""
    return sum(Model.objects.filter(status="IN_REVIEW").count() for Model in MODELS.values())


# From the first check until the borrower is paid.
UNDER_WAY = ["IN_REVIEW", "NEEDS_INFO", "LISTED", "SIGNING", "FUNDING"]


def under_way() -> dict[str, int]:
    """{status: how many requests}, both kinds together. A lend request ends its way when it opens."""
    counts = dict.fromkeys(UNDER_WAY, 0)
    for Model in MODELS.values():
        found = Model.objects.filter(status__in=UNDER_WAY).values_list("status")
        for status, count in found.annotate(Count("pk")).order_by():
            counts[status] += count
    return counts


def find_request(kind: str, pk):
    Model = MODELS.get(kind)
    return Model.objects.filter(pk=pk).first() if Model else None


@dataclass(frozen=True)
class Approval:
    """What staff may approve. The page shows it, and `approve` checks it again."""

    lowest: Decimal
    highest: Decimal
    # Why less than the person asked for, or why nothing at all.
    limited_by: str = ""
    problem: DomainError | None = None
    run_again: bool = False


def _out_of_date(decision: Decision, limits: dict) -> bool:
    """Too old, or made in the other scenario, where another legal cap and score apply."""
    age = (today() - decision.made_on).days
    return age > limits["decision_valid_days"] or decision.scenario != limits["active_scenario"]


def _has_no_history(decision: Decision) -> bool:
    return decision.grade == NO_SCORE_GRADE or any(
        rule["code"] == STARTER_RULE and rule["outcome"] == FAILED for rule in decision.rules
    )


def _stopped() -> DomainError:
    text = "A stop rule failed. Nobody can approve this request."
    return NotAllowed("stop_rule_failed", text)


def _borrow_approval(request: BorrowRequest, limits: dict) -> Approval:
    user, decision = request.user, request.decision
    lowest, highest, limited_by = limits["min_loan_amount"], request.amount, ""
    problem, run_again = None, False
    if _out_of_date(decision, limits):
        run_again = True
        text = "The credit check is out of date. Run it again first."
        problem = Conflict("decision_out_of_date", text)
    elif decision.result == Decision.Result.DECLINE:
        problem = _stopped()
    elif decision.grade == NOT_ACCEPTED_GRADE:
        problem = NotAllowed("grade_not_accepted", "Grade D is not accepted.")
    elif _has_no_history(decision):
        starter = limits["starter_limit_no_history"]
        room = starter - cde.owed_here(user) - _open_totals(user, besides=request).amount
        if room < highest:
            highest = max(room, Decimal(0))
            limited_by = (
                f"Without credit history a person can owe at most NPR {rupees(starter)} in total."
            )
    return Approval(lowest, highest, limited_by, problem, run_again)


def _lend_approval(request: LendRequest, limits: dict) -> Approval:
    user, cap = request.user, limits["lender_cap_total"]
    highest, limited_by, problem = request.amount, "", None
    if any(check["effect"] == "STOP" for check in request.checks):
        problem = _stopped()
    room = cap - lent_by(user) - _offered(user, besides=request)
    if room < highest:
        highest = max(room, Decimal(0))
        limited_by = f"One person can lend at most NPR {rupees(cap)} in total."
    return Approval(limits["min_pledge"], highest, limited_by, problem)


def approval_for(request) -> Approval:
    is_borrow = request.kind == "borrow"
    find = _borrow_approval if is_borrow else _lend_approval
    may = find(request, platform_settings())
    if may.problem is None:
        try:
            # Staff can have blocked the person since they asked.
            check_person(request.user, Role.BORROWER if is_borrow else Role.LENDER)
            if may.highest < may.lowest:
                raise NotAllowed("no_room", f"Nothing can be approved. {may.limited_by}".strip())
        except NotAllowed as error:
            may = replace(may, problem=error)
    return may


def _for_staff(request, actor):
    """The request, locked, if this person may decide on it now."""
    request = locked(request)
    if request.user_id == actor.pk:
        raise NotAllowed("own_request", "You cannot decide on your own request.")
    if request.status != "IN_REVIEW":
        raise Conflict("move_not_allowed", "This request is no longer waiting for staff.")
    return request


def _staff_text(text: str) -> str:
    text = " ".join(text.split())
    if not text:
        raise DomainError("reason_required", "Give a reason.", field="reason")
    if len(text) > REASON_LENGTH:
        raise DomainError(
            "reason_too_long", f"Use at most {REASON_LENGTH} characters.", field="reason"
        )
    return text


def _tell(request, what: str, **data):
    notify.tell(
        request.user, f"{request.kind}_{what}", about=request.kind, about_id=request.pk, **data
    )


@transaction.atomic
def approve(request, *, amount: Decimal, reason: str, actor):
    """List a borrow request or open a lend request, for the amount asked for or less.

    The user sees the reason only when the amount is lower.
    """
    request = _for_staff(request, actor)
    reason = _staff_text(reason)
    may, limits = approval_for(request), platform_settings()
    if may.problem:
        raise may.problem
    if amount > may.highest:
        text = f"You can approve at most NPR {rupees(may.highest)}. {may.limited_by}".strip()
        raise DomainError("amount_too_high", text, field="amount")
    if amount < may.lowest:
        text = f"The smallest amount is NPR {rupees(may.lowest)}."
        raise DomainError("amount_too_low", text, field="amount")
    amount = _money(amount)
    is_less = amount < request.asked_amount
    request.amount = amount
    changes = {"amount": amount, "reasons": [_reason("STAFF", reason)] if is_less else []}
    if request.kind == "borrow":
        rate = limits["rate_by_grade"].get(request.decision.grade, limits["max_rate_pct"])
        changes |= {"fee": _fee(amount, limits), **_terms(request, rate)}
    else:
        changes["open_until"] = _open_until(limits)
    asked = rupees(request.asked_amount)
    note = f"NPR {rupees(amount)} of NPR {asked}. {reason}" if is_less else reason
    status = "LISTED" if request.kind == "borrow" else "OPEN"
    move(request, status, actor=actor, note=note, **changes)
    if is_less:
        _tell(request, "approved_less", amount=rupees(amount), asked=asked)
    else:
        _tell(request, "approved", amount=rupees(amount))
    return request


@transaction.atomic
def ask_question(request, *, text: str, actor):
    request = _for_staff(request, actor)
    text = _staff_text(text)
    Question.objects.create(
        **{f"{request.kind}_request": request},
        text=text,
        asked_by_id=actor.pk,
        asked_by=actor_name(actor),
        asked_on=today(),
    )
    move(request, "NEEDS_INFO", actor=actor, note=text)
    _tell(request, "question")
    return request


@transaction.atomic
def decline(request, *, reason: str, actor):
    """The user sees the reason."""
    request = _for_staff(request, actor)
    reason = _staff_text(reason)
    move(request, "DECLINED", actor=actor, note=reason, reasons=[_reason("STAFF", reason)])
    _tell(request, "declined", amount=rupees(request.amount))
    return request


def run_again(request: BorrowRequest, *, actor) -> BorrowRequest:
    """A new credit check for a request whose last one is out of date.

    A "no" declines it, as the first time. Otherwise staff still decide, also after a clear
    "yes": someone was already looking at it. Not in one transaction: see `cde.decide_for`.
    """
    with transaction.atomic():
        request = _for_staff(request, actor)
        if not approval_for(request).run_again:
            raise Conflict("decision_valid", "The credit check is still valid.")
    status, note, changes = _borrow_outcome(request, _borrow_decision(request))
    with transaction.atomic():
        request = _for_staff(request, actor)
        if status == Borrow.DECLINED:
            move(request, status, actor=actor, note=note, **changes)
            _tell(request, "declined", amount=rupees(request.amount))
            return request
        changes["reasons"] = changes["reasons"] or request.reasons
        for name, value in changes.items():
            setattr(request, name, value)
        request.save(update_fields=list(changes))
        _write_history(request, request.status, actor=actor, note=note)
    return request


@transaction.atomic
def open_document(pk: int, *, actor) -> RequestDocument | None:
    """For staff. Writes down who opened the file, every time."""
    document = (
        RequestDocument.objects.select_related("question__borrow_request", "question__lend_request")
        .filter(pk=pk)
        .first()
    )
    if document:
        record(actor, "request.file_opened", f"{document} of {document.question.request}")
    return document


# --- Reading and cancelling ---


def borrow_requests(user):
    close_expired()
    return (
        BorrowRequest.objects.filter(user=user)
        .select_related("decision", "listing", "agreement")
        .prefetch_related("questions__documents", "listing__pledges", "moves")
    )


def lend_requests(user):
    close_expired()
    return LendRequest.objects.filter(user=user).prefetch_related("questions__documents", "pledges")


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
        questions = Question.objects.filter(
            Q(borrow_request__user__in=users) | Q(lend_request__user__in=users)
        )
        RequestDocument.objects.filter(question__in=questions).delete()
        questions.delete()
        BorrowRequest.objects.filter(user__in=users).delete()
        LimitCheck.objects.filter(user__in=users).delete()
        LendRequest.objects.filter(user__in=users).delete()
        cursor.execute("SET LOCAL p2p.demo_reset = 'off'")
