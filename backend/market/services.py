"""The marketplace: listings of approved borrow requests, and pledges. docs/LOS.md.

A pledge is a promise: no money moves here. Everyone who changes something takes the locks in the
same order, so they wait for each other and never block each other: the lender, the borrow
request, the lend request.
"""

from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal

from django.db import connection, transaction
from django.db.models import Q, Sum

from cde.engine import POINTS, plain
from cde.models import Decision
from core.clock import today
from core.exceptions import Conflict, DomainError, NotAllowed
from core.models import Role
from core.services import platform_settings, record
from core.setting_fields import GRADES
from los import services as los
from los.models import BorrowRequest, LendRequest
from notify import services as notify

from .models import Listing, Pledge

ACTIVE = Pledge.Status.ACTIVE
Borrow, Lend = BorrowRequest.Status, LendRequest.Status


# --- Adding up ---


def pledged(record_with_pledges) -> Decimal:
    """What is promised or already lent, of a listing or out of a lend request."""
    used = (ACTIVE, Pledge.Status.LENT)
    return sum(
        (p.amount for p in record_with_pledges.pledges.all() if p.status in used), Decimal(0)
    )


def active_pledges(record_with_pledges) -> list[Pledge]:
    return [p for p in record_with_pledges.pledges.all() if p.status == ACTIVE]


def left_of(item: Listing | LendRequest) -> Decimal:
    """What a listing still needs, or what a lend request can still be used for."""
    whole = item.request.amount if isinstance(item, Listing) else item.amount
    return whole - pledged(item)


# --- What happens to a borrow request ---


def follow(request: BorrowRequest, old: str):
    """Runs after every move of a borrow request, in the same transaction."""
    if request.status == Borrow.LISTED:
        now = today()
        Listing.objects.get_or_create(
            request=request,
            defaults={
                "opened_on": now,
                "open_until": now + timedelta(days=platform_settings()["listing_days"]),
            },
        )
    elif request.status == Borrow.SIGNING:
        amount = plain(request.amount)
        notify.tell(
            request.user, "borrow_filled", about="borrow", about_id=request.pk, amount=amount
        )
        for pledge in active_pledges(request.listing):
            _tell(pledge, "pledge_filled")
    elif request.status == Borrow.PAID_OUT:
        for pledge in Pledge.objects.filter(listing__request=request, status=ACTIVE):
            _close(pledge, Pledge.Status.LENT, actor=None)
    elif request.status in (Borrow.EXPIRED, Borrow.CANCELLED, Borrow.REFUNDED):
        _return_all(request)
        if request.status == Borrow.EXPIRED:
            amount = plain(request.amount)
            code = "borrow_unsigned" if old == Borrow.SIGNING else "borrow_expired"
            notify.tell(request.user, code, about="borrow", about_id=request.pk, amount=amount)


def _tell(pledge: Pledge, code: str):
    amount = plain(pledge.amount)
    notify.tell(pledge.lender, code, about="pledge", about_id=pledge.pk, amount=amount)


def _return_all(request: BorrowRequest):
    """The loan will not happen, so every lender can use their amount again."""
    pledges = Pledge.objects.filter(listing__request=request, status=ACTIVE)
    for pledge in pledges.select_related("lender").order_by("lend_request_id"):
        _end(pledge, Pledge.Status.RETURNED, actor=None)
        if request.status != Borrow.REFUNDED:  # `money` knows who has sent something
            _tell(pledge, "pledge_returned")


def _close(pledge: Pledge, status: str, *, actor):
    """The caller holds the lock of the borrow request."""
    pledge.status = status
    pledge.ended_on = today()
    pledge.save(update_fields=["status", "ended_on"])
    record(actor, "pledge.status", str(pledge), old=str(ACTIVE), new=str(status))


def _end(pledge: Pledge, status: str, *, actor):
    """It ends without a loan, so the amount goes back to the lend request."""
    _close(pledge, status, actor=actor)
    lend_request = los.locked(pledge.lend_request)
    if lend_request.status == Lend.USED_UP:
        is_over = lend_request.open_until < today()
        los.move(lend_request, Lend.EXPIRED if is_over else Lend.OPEN, note="A pledge came back")


# --- What lenders see ---


def _grades_from(lowest: str) -> list[str]:
    """The grades someone accepts who accepts `lowest`. The best is first."""
    return GRADES[: GRADES.index(lowest) + 1]


def _with_details(listings):
    return listings.select_related(
        "request__decision", "request__user__registration__personal"
    ).prefetch_related("pledges")


def _open_listings():
    """Without blocked borrowers, and without rates that are not allowed any more: the scenario
    can have been switched back since."""
    return Listing.objects.filter(
        request__status=Borrow.LISTED,
        request__user__is_active=True,
        request__rate_pct__lte=platform_settings()["max_rate_pct"],
        open_until__gte=today(),
    )


def listings(
    user,
    *,
    lowest_grade: str | None = None,
    most: Decimal | None = None,
    longest: int | None = None,
):
    """What this lender can look at now. Those that end first come first."""
    los.check_person(user, Role.LENDER)
    los.close_expired()
    found = _with_details(_open_listings()).exclude(request__user=user)
    if lowest_grade:
        found = found.filter(request__decision__grade__in=_grades_from(lowest_grade))
    if most is not None:
        found = found.filter(request__amount__lte=most)
    if longest is not None:
        found = found.filter(request__term_months__lte=longest)
    return found


def matches(lend_request: LendRequest):
    """Listings that fit the lend request. Only a suggestion: the lender confirms each one."""
    if lend_request.status != Lend.OPEN:
        return Listing.objects.none()
    mine = Pledge.objects.filter(lender=lend_request.user, status=ACTIVE)
    return listings(
        lend_request.user,
        lowest_grade=lend_request.lowest_grade,
        longest=lend_request.longest_term_months,
    ).exclude(pk__in=mine.values("listing"))


def find_listing(user, pk) -> Listing | None:
    """An open one, or one this lender has pledged to."""
    los.check_person(user, Role.LENDER)
    mine = Pledge.objects.filter(lender=user).values("listing")
    open_now = _open_listings().exclude(request__user=user).values("pk")
    return (
        _with_details(Listing.objects.filter(pk=pk))
        .filter(Q(pk__in=mine) | Q(pk__in=open_now))
        .first()
    )


@dataclass(frozen=True)
class Strength:
    code: str  # of the rule; the app translates it
    name: str
    level: str


STRONG, FAIR, WEAK, UNKNOWN = "STRONG", "FAIR", "WEAK", "UNKNOWN"
LOANS_HERE = "platform.loans_repaid"


def _level(rule: dict) -> str:
    # Nobody has a record here before their first loan, so that is not a weakness.
    if rule["value"] is None or (rule["field"] == LOANS_HERE and not rule["value"]):
        return UNKNOWN
    percent = 100 * rule["points"] / rule["max_points"]
    return STRONG if percent >= 75 else FAIR if percent >= 40 else WEAK


def why_this_grade(decision: Decision) -> list[Strength]:
    """How strong each part of the score is, in words. Never the borrower's own numbers."""
    return [
        Strength(rule["code"], rule["name"], _level(rule))
        for rule in decision.rules
        if rule["group"] == POINTS and rule["max_points"]
    ]


# --- Pledging ---


def open_lend_requests(user) -> list[LendRequest]:
    """Those that can still be used. The one that ends first comes first."""
    return list(
        LendRequest.objects.filter(user=user, status=Lend.OPEN, open_until__gte=today())
        .prefetch_related("pledges")
        .order_by("open_until", "created_at")
    )


def fits(listing: Listing, lend_request: LendRequest) -> bool:
    request = listing.request
    return (
        request.decision.grade in _grades_from(lend_request.lowest_grade)
        and request.term_months <= lend_request.longest_term_months
    )


@dataclass(frozen=True)
class Offer:
    """What this lender may pledge now. The app shows it, and `pledge` checks it again."""

    lowest: Decimal = Decimal(0)
    highest: Decimal = Decimal(0)
    left: Decimal = Decimal(0)
    # Why not more than `highest`.
    limited_by: DomainError | None = None
    # Why nothing at all.
    problem: DomainError | None = None


def _promised_to(borrower, lender) -> Decimal:
    """To all loans of this borrower together, also those that run already."""
    promised = Pledge.objects.filter(
        lender=lender, listing__request__user=borrower, status=ACTIVE
    ).aggregate(total=Sum("amount"))
    return (promised["total"] or Decimal(0)) + los.lent_by(lender, borrower=borrower)


def _too_much(code: str, text: str) -> DomainError:
    return DomainError(code, text, field="amount")


def _small_rest(left: Decimal, smallest: Decimal) -> DomainError:
    """Nobody could pledge a rest below the smallest pledge, so the loan would never fill."""
    text = (
        f"This loan needs NPR {plain(left)} more. Leave nothing, or at least NPR {plain(smallest)}."
    )
    return _too_much("small_rest", text)


def _closed(listing: Listing, user) -> DomainError | None:
    if listing.request.user_id == user.pk:
        return NotAllowed("own_listing", "You cannot lend to yourself.")
    if listing.request.status == Borrow.SIGNING:
        return Conflict("listing_full", "Other lenders have already promised all of this loan.")
    if not _open_listings().filter(pk=listing.pk).exists():
        return Conflict("listing_closed", "This loan is no longer open for lenders.")
    if listing.pledges.filter(lender=user, status=ACTIVE).exists():
        text = "You already have a pledge for this loan. Cancel it first to change the amount."
        return Conflict("already_pledged", text)
    return None


def offer_for(user, listing: Listing) -> Offer:
    left = left_of(listing)
    if problem := _closed(listing, user):
        return Offer(left=left, problem=problem)
    open_requests = open_lend_requests(user)
    if not open_requests:
        text = "Make a lend request first. It must be open before you can pledge."
        return Offer(left=left, problem=Conflict("lend_request_needed", text))
    usable = [left_of(item) for item in open_requests if fits(listing, item)]
    if not usable:
        text = "This loan has a lower grade or a longer time than your lend request accepts."
        return Offer(left=left, problem=Conflict("does_not_fit", text))

    limits = platform_settings()
    cap, smallest = limits["lender_cap_per_borrower"], limits["min_pledge"]
    room = max(cap - _promised_to(listing.request.user, user), Decimal(0))
    lowest = min(smallest, left)
    text = f"You can lend at most NPR {plain(cap)} to one borrower."
    options = [(room, _too_much("borrower_cap", text))]
    text = f"Your lend request has NPR {plain(max(usable))} left."
    options.append((max(usable), _too_much("lend_request_left", text)))
    highest, limited_by = min(options, key=lambda option: option[0])
    if highest >= left:
        highest, text = left, f"This loan needs only NPR {plain(left)} more."
        limited_by = _too_much("amount_left", text)
    elif highest > left - smallest:
        highest, limited_by = max(left - smallest, Decimal(0)), _small_rest(left, smallest)
    if highest < lowest:
        problem = Conflict(limited_by.code, limited_by.message)
        return Offer(lowest=lowest, left=left, problem=problem)
    return Offer(lowest=lowest, highest=highest, left=left, limited_by=limited_by)


@transaction.atomic
def pledge(user, listing: Listing, *, amount: Decimal, accepts_risk: bool) -> Pledge:
    """Promise part of a loan. The last part moves the loan to signing. No money moves."""
    if not accepts_risk:
        text = "Confirm that you can lose all of this money."
        raise DomainError("risk_not_accepted", text, field="accepts_risk")
    los.one_at_a_time(user)
    los.check_person(user, Role.LENDER)
    # Two lenders who want the last part wait for each other here.
    request = los.locked(listing.request)
    listing = Listing.objects.select_related("request__decision", "request__user").get(
        request=request
    )
    # In the same order as `_return_all`, so what is left cannot change until we are done.
    list(LendRequest.objects.select_for_update().filter(user=user, status=Lend.OPEN).order_by("pk"))
    offer = offer_for(user, listing)
    if offer.problem:
        raise offer.problem
    if amount > offer.highest:
        raise offer.limited_by
    smallest = platform_settings()["min_pledge"]
    if amount < offer.lowest:
        text = f"The smallest pledge is NPR {plain(offer.lowest)}."
        raise DomainError("amount_too_low", text, field="amount")
    if 0 < offer.left - amount < smallest:
        raise _small_rest(offer.left, smallest)
    lend_request = next(
        item for item in open_lend_requests(user) if fits(listing, item) and left_of(item) >= amount
    )
    made = Pledge.objects.create(
        listing=listing,
        lend_request=lend_request,
        lender=user,
        amount=amount,
        pledged_on=today(),
    )
    record(user, "pledge.status", str(made), new=str(ACTIVE), note=f"{plain(amount)} to {listing}")
    if left_of(lend_request) == amount:  # worked out before this pledge
        los.move(lend_request, Lend.USED_UP, note="All of it is pledged")
    if offer.left == amount:
        los.move(listing.request, Borrow.SIGNING, note="Fully pledged")
    return made


def pledges_of(user):
    """Of a lender, newest first."""
    los.close_expired()
    return (
        Pledge.objects.filter(lender=user)
        .select_related(
            "listing__request__decision",
            "listing__request__user__registration__personal",
            "signature",
        )
        .prefetch_related("moves")
    )


def pledges_about(request: BorrowRequest | LendRequest):
    """For staff: the pledges for a borrow request, or those made from a lend request."""
    about = {"listing__request": request} if request.kind == "borrow" else {"lend_request": request}
    return Pledge.objects.filter(**about).select_related(
        "lender__registration__personal", "listing__request__user__registration__personal"
    )


def can_cancel(pledge: Pledge) -> bool:
    """Until the loan is full. After that the others count on it."""
    return pledge.status == ACTIVE and pledge.listing.request.status == Borrow.LISTED


@transaction.atomic
def cancel_pledge(pledge: Pledge) -> Pledge:
    """By the lender who made it."""
    los.locked(pledge.listing.request)
    pledge = Pledge.objects.select_related("lender", "listing__request").get(pk=pledge.pk)
    if not can_cancel(pledge):
        raise Conflict("cannot_cancel_pledge", "This pledge can no longer be cancelled.")
    _end(pledge, Pledge.Status.CANCELLED, actor=pledge.lender)
    return pledge


# --- Reset demo ---


def end_loans_with(users):
    """For "Reset demo" only: a full loan of someone else would miss the part of a demo lender."""
    full = BorrowRequest.objects.filter(
        status__in=[Borrow.SIGNING, Borrow.FUNDING],
        listing__pledges__lender__in=users,
        listing__pledges__status=ACTIVE,
    ).exclude(user__in=users)
    for request in full.distinct():
        end = Borrow.EXPIRED if request.status == Borrow.SIGNING else Borrow.REFUNDED
        los.move(request, end, note="The demo was reset")


def forget_market(users):
    """For "Reset demo" only, before the requests go. Others who met a demo person get back what
    they promised. The database refuses this delete without the switch."""
    with transaction.atomic(), connection.cursor() as cursor:
        theirs = Q(lender__in=users) | Q(listing__request__user__in=users)
        for pledge in Pledge.objects.filter(theirs, status=ACTIVE).exclude(lender__in=users):
            _end(pledge, Pledge.Status.RETURNED, actor=None)
            _tell(pledge, "pledge_returned")
        cursor.execute("SET LOCAL p2p.demo_reset = 'on'")
        Pledge.objects.filter(theirs).delete()
        Listing.objects.filter(request__user__in=users).delete()
        cursor.execute("SET LOCAL p2p.demo_reset = 'off'")
