"""The sidebar: which pages there are, in which group, and what waits behind each."""

from dataclasses import dataclass

from cde import services as cde
from complaints import services as complaints
from core import services as core
from integrations import services as integrations
from los import services as los
from recovery import services as recovery
from reports import services as reports

from . import services


@dataclass(frozen=True)
class Page:
    key: str  # as in core.services.PAGE_ROLES
    label: str
    icon: str
    # The url names that belong to it start with this. The first page of it is named `portal:key`.
    prefix: str


GROUPS = [
    ("", [Page("dashboard", "Dashboard", "dashboard", "dashboard")]),
    (
        "Daily work",
        [
            Page("requests", "Requests", "hourglass", "request"),
            Page("users", "Users", "group", "user"),
            Page("late", "Late loans", "calendar", "late"),
            Page("complaints", "Complaints", "feedback", "complaint"),
        ],
    ),
    (
        "Money",
        [
            Page("escrow", "Escrow", "receipt", "escrow"),
            Page("mifos", "Mifos", "bank", "mifos"),
            Page("check", "Daily check", "fact_check", "check"),
        ],
    ),
    (
        "Control",
        [
            Page("rules", "Credit rules", "rule", "rules"),
            Page("settings", "Settings", "tune", "settings"),
            Page("staff", "Staff", "manage_accounts", "staff"),
            Page("audit", "Audit log", "history", "audit"),
        ],
    ),
    (
        "Demo",
        [
            Page("balances", "Bank balances", "wallet", "balance"),
            Page("demo", "Demo tools", "science", "demo"),
        ],
    ),
]

# {page: how much there waits for this person}. Asked only for pages they may open.
WAITING = {
    "requests": lambda user: los.waiting_count(),
    "users": lambda user: services.count_by_status()["submitted"],
    "late": lambda user: recovery.waiting_for_second(user),
    "complaints": lambda user: complaints.listed().count(),
    "mifos": lambda user: integrations.refused_count(),
    "check": lambda user: int(reports.has_problem()),
    "rules": lambda user: int(cde.waits_for(user)),
}


def sidebar(user, here: str) -> list[dict]:
    """The groups with the pages this person may open. `here`: the url name of the page now."""
    allowed, shown = set(core.staff_menu(user)), []
    for title, pages in GROUPS:
        items = [
            {
                "page": page,
                "address": f"portal:{page.key}",
                "is_here": here.startswith(page.prefix),
                "waiting": WAITING[page.key](user) if page.key in WAITING else 0,
            }
            for page in pages
            if page.key in allowed
        ]
        if items:
            shown.append({"title": title, "items": items})
    return shown
