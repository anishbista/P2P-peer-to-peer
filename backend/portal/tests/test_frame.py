"""The sidebar, the top bar and the search."""

import re

import pytest
from django.urls import get_resolver, reverse

from complaints.models import Complaint
from core.services import PAGE_ROLES
from los.tests.conftest import app, demo, mock_mode, person  # noqa: F401  (shared fixtures)
from market.tests.conftest import lender, listed  # noqa: F401
from money.tests.conftest import paid, running, signed  # noqa: F401
from portal import navigation, search
from recovery import services as recovery
from recovery.tests.conftest import defaulted, staff  # noqa: F401


@pytest.fixture
def as_(client, staff):  # noqa: F811
    def sign_in(role):
        user = staff(role)
        client.force_login(user)
        return client

    return sign_in


def text(response):
    assert response.status_code == 200
    return response.content.decode()


def menu(page):
    nav = re.search(r'<nav aria-label="Main">(.*?)</nav>', page, re.DOTALL)[1]
    return re.findall(r"<span>([^<]+)</span>", nav)


def look_for(browser, what):
    return text(browser.get(reverse("portal:search"), {"q": what}))


# --- The menu ---


def test_every_page_is_in_the_menu():
    pages = [page.key for _, group in navigation.GROUPS for page in group]
    assert sorted(pages) == sorted(PAGE_ROLES)
    assert set(navigation.WAITING) <= set(pages)
    # Each address of the portal lights up at most one page.
    names = [name for name in get_resolver("portal.urls").reverse_dict if isinstance(name, str)]
    for name in names:
        lit = [p.key for _, g in navigation.GROUPS for p in g if name.startswith(p.prefix)]
        assert len(lit) <= 1, name


def test_everyone_sees_their_own_pages(as_, admin_client):
    page = text(as_("Reviewer").get(reverse("portal:dashboard")))
    assert menu(page) == ["Dashboard", "Requests", "Users", "Late loans", "Complaints"]
    page = text(as_("Finance").get(reverse("portal:check")))
    assert menu(page) == [
        "Dashboard",
        "Late loans",
        "Complaints",
        "Escrow",
        "Mifos",
        "Daily check",
    ]
    assert re.search(r'aria-current="page">[^/]*</span> <span>Daily check', page)
    assert page.count('aria-current="page"') == 1
    page = text(as_("Auditor").get(reverse("portal:audit")))
    assert menu(page) == ["Audit log"]
    assert 'role="search" action' not in page  # nothing this role could find
    assert "Auditor" in page
    assert "All records" in text(admin_client.get(reverse("portal:users")))


def test_the_numbers_in_the_menu(app, as_):  # noqa: F811
    def count(page, label):
        found = re.search(rf'<span>{label}</span> <span class="count"[^>]*>(\d+)', page)
        return int(found[1]) if found else 0

    browser = as_("Reviewer")
    page = text(browser.get(reverse("portal:dashboard")))
    assert [count(page, name) for name in ("Requests", "Complaints")] == [0, 0]
    app("DEMO-B03").borrow()
    app("DEMO-L02").lend()
    app("DEMO-B01").post("complaints/", {"topic": "OTHER", "text": "Hello?"})
    assert Complaint.objects.count() == 1
    page = text(browser.get(reverse("portal:dashboard")))
    assert [count(page, name) for name in ("Requests", "Complaints")] == [2, 1]


def test_a_write_off_waits_only_for_the_others(defaulted, staff):  # noqa: F811
    _, _, loan = defaulted()
    first, second = staff(), staff("Finance")
    recovery.ask_write_off(loan, reason="Gone", actor=first)
    assert (recovery.waiting_for_second(first), recovery.waiting_for_second(second)) == (0, 1)


def test_the_no_access_page_has_the_frame(as_):
    response = as_("Auditor").get(reverse("portal:settings"))
    assert response.status_code == 403
    assert menu(response.content.decode()) == ["Audit log"]


def test_the_login_page_says_demo_and_shows_no_menu(client, db):
    page = text(client.get(reverse("portal:login")))
    assert 'class="demo-strip">Demo<' in page
    assert "Main" not in page


# --- Search ---


def test_finding_a_person(running, as_):  # noqa: F811
    maya, _ = running()
    loan = maya.user.loans.get()
    browser = as_("Reviewer")
    user = reverse("portal:user", args=[maya.user.registration.pk])
    request = reverse("portal:request", args=["borrow", loan.pk])
    late = reverse("portal:late-loan", args=[loan.pk])
    for what in ("maya", "Demo MAYA", "9790000106", "979-0000 106", f"User {maya.user.pk}"):
        page = look_for(browser, what)
        assert all(address in page for address in (user, request, late)), what
        assert "Sita Demo" not in page
    for number in (str(loan.pk), str(loan.pk)[:8], str(loan.pk)[:8].upper()):
        page = look_for(browser, number)
        assert request in page
        assert late in page


def test_everyone_finds_only_what_they_may_open(running, as_):  # noqa: F811
    maya, _ = running()
    loan = maya.user.loans.get()
    page = look_for(as_("Finance"), "maya")
    assert reverse("portal:late-loan", args=[loan.pk]) in page
    assert reverse("portal:request", args=["borrow", loan.pk]) not in page
    assert reverse("portal:user", args=[maya.user.registration.pk]) not in page
    assert as_("Auditor").get(reverse("portal:search"), {"q": "maya"}).status_code == 403


def test_finance_cannot_find_someone_by_the_national_id(running, staff):  # noqa: F811
    maya, _ = running()
    number = maya.user.registration.nid.nid_number
    assert [item.user for item in search.find(staff("Reviewer"), number)["users"].items] == [
        maya.user
    ]
    found = search.find(staff("Finance"), number)
    assert set(found) == {"loans"}
    assert not found["loans"].items


def test_strange_searches(as_, demo):  # noqa: F811
    browser = as_("Admin")
    assert "Type at least 2" in look_for(browser, " a ")
    assert "Type at least 2" in text(browser.get(reverse("portal:search")))
    for what in ("%%", "' OR 1=1 --", "User 99999999999", "zzzz", "+977", "x" * 500):
        assert "Nothing was found" in look_for(browser, what) or what == "+977"
    page = look_for(browser, "<script>alert(1)</script>")
    assert "<script>alert(1)" not in page


def test_only_the_first_ten(as_, demo):  # noqa: F811
    page = look_for(as_("Reviewer"), "Demo")
    assert page.count(reverse("portal:users") + "users/") == search.MOST
    assert "See all users with" in page


def test_search_needs_a_login(client, db):
    assert "login" in client.get(reverse("portal:search"), {"q": "maya"}).url
