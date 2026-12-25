"""One search box for users, requests and loans. Everyone finds only what their role may open."""

import re
from dataclasses import dataclass, field

from django.db.models import Q

from core.services import may_open
from loans.models import Loan
from los.models import BorrowRequest, LendRequest

from . import services

# Who may see the results of each part: whoever may open their page.
PAGES = {"users": "users", "requests": "requests", "loans": "late"}
SHORTEST = 2
MOST = 10


@dataclass(frozen=True)
class Found:
    title: str
    items: list = field(default_factory=list)
    more: bool = False  # there are others that are not shown


def can_search(user) -> bool:
    return any(may_open(user, page) for page in PAGES.values())


def _mobile(text: str) -> str:
    """The digits, also when typed as "979-0000 106". Empty: this is no number."""
    digits = re.sub(r"[\s-]", "", text)
    return digits if re.fullmatch(r"\+?\d{4,}", digits) else ""


def _person(text: str, path: str) -> Q:
    """Every word is in the name, or it is the mobile number, or "User 12" of the audit log."""
    name = Q()
    for word in text.split():
        name &= (
            Q(**{f"{path}__registration__personal__first_name__icontains": word})
            | Q(**{f"{path}__registration__personal__middle_name__icontains": word})
            | Q(**{f"{path}__registration__personal__last_name__icontains": word})
        )
    found = name
    if digits := _mobile(text):
        found |= Q(**{f"{path}__username__contains": digits})
    if number := re.fullmatch(r"(?:user\s+)(\d{1,9})", text, re.IGNORECASE):
        found |= Q(**{path: int(number[1])})
    return found


def _number(text: str) -> Q:
    """The start of a loan or request number is enough. A loan has the number of its request."""
    is_number = re.fullmatch(r"[0-9a-f][0-9a-f-]{3,35}", text.lower())
    return Q(pk__startswith=text.lower()) if is_number else Q(pk__in=[])


def _cut(title: str, found) -> Found:
    items = list(found[: MOST + 1])
    return Found(title, items[:MOST], more=len(items) > MOST)


def _requests(text: str) -> Found:
    who = "user__registration__personal"
    match = _person(text, "user") | _number(text)
    items = [
        item
        for Model in (BorrowRequest, LendRequest)
        for item in Model.objects.filter(match).select_related(who)[: MOST + 1]
    ]
    items.sort(key=lambda item: item.created_at, reverse=True)
    return Found("Requests", items[:MOST], more=len(items) > MOST)


def _loans(text: str) -> Found:
    found = Loan.objects.filter(_person(text, "borrower") | _number(text))
    return _cut(
        "Loans",
        found.select_related("borrower__registration__personal", "request").order_by("-created_at"),
    )


def _users(text: str) -> Found:
    """As on the page of the users, which also finds a National ID number."""
    number = re.fullmatch(r"(?:user\s+)(\d{1,9})", text, re.IGNORECASE)
    if number:
        return _cut("Users", services.list_users().filter(user=int(number[1])))
    found = services.list_users(search=text)
    if digits := _mobile(text):
        found = (found | services.list_users(search=digits)).distinct()
    return _cut("Users", found)


PARTS = {"users": _users, "requests": _requests, "loans": _loans}


def find(user, text: str) -> dict[str, Found]:
    """{part: what was found}, only the parts this person may open. Empty for a text too short."""
    text = " ".join(text.split())
    if len(text) < SHORTEST:
        return {}
    return {part: search(text) for part, search in PARTS.items() if may_open(user, PAGES[part])}
