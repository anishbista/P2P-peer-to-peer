"""Step 8: listings and pledges."""

from datetime import timedelta
from decimal import Decimal
from threading import Barrier, Thread

import pytest
from django.contrib.auth import get_user_model
from django.db import DatabaseError, connection, transaction

from core.clock import today
from core.models import AuditLog, DemoClock
from core.services import set_roles, switch_scenario, update_settings
from demo import services as demo_tools
from los import services as los
from los.models import BorrowRequest, LendRequest
from market import services
from market.models import Listing, Pledge
from notify.models import Notification

from .conftest import LENDERS, App, pledge


def code(response):
    return response.status_code, response.json()["code"]


def messages(user):
    return list(Notification.objects.filter(user=user).values_list("code", flat=True))


def status(sender):
    return sender.get("lend-requests/").json()["results"][0]["status"]


# --- "Done when" ---


def test_prakash_can_pledge_25000_and_not_more(listed, lender):
    listing, prakash = listed(), lender()
    offer = prakash.get(f"listings/{listing.pk}/").json()["offer"]
    assert (offer["lowest"], offer["highest"]) == ("1000.00", "25000.00")
    for amount in ("25000.01", "25001", "30000"):
        assert code(pledge(prakash, listing, amount)) == (400, "borrower_cap")
    assert not Pledge.objects.exists()
    response = pledge(prakash, listing)
    assert response.status_code == 201, response.content
    assert response.json()["listing"]["left"] == "175000.00"


def test_an_open_lend_request_comes_first(listed, app):
    listing, prakash = listed(), app("DEMO-L01")
    found = prakash.get("listings/").json()
    assert (found["has_lend_request"], found["results"][0]["fits"]) == (False, True)
    detail = prakash.get(f"listings/{listing.pk}/").json()
    assert detail["offer"]["problem"]["code"] == "lend_request_needed"
    assert code(pledge(prakash, listing)) == (409, "lend_request_needed")
    prakash.lend()
    assert pledge(prakash, listing).status_code == 201


def test_four_pledges_use_up_100000(listed, lender):
    switch_scenario("CAP_LIFTED", actor=None)
    prakash = lender()
    sita, ramesh, maya = (listed(name) for name in ("DEMO-B01", "DEMO-B02", "DEMO-B06"))
    for listing in (sita, ramesh, maya):
        assert pledge(prakash, listing).status_code == 201
        assert status(prakash) == "OPEN"
    request = prakash.get("lend-requests/").json()["results"][0]
    assert request["left"] == "25000.00"
    nirmala = listed("DEMO-B07", amount="300000")  # so little that no staff are needed
    assert pledge(prakash, nirmala).status_code == 201
    request = prakash.get("lend-requests/").json()["results"][0]
    assert (request["status"], request["left"]) == ("USED_UP", "0.00")


def test_eight_lenders_fill_sitas_loan(listed, lender, app):
    listing = listed()
    lenders = [lender(name) for name in LENDERS]
    for sender in lenders[:7]:
        assert pledge(sender, listing).status_code == 201
    mine = app("DEMO-B01").get("borrow-requests/").json()["results"][0]
    assert (mine["status"], mine["pledged"]) == ("LISTED", "175000.00")
    assert pledge(lenders[7], listing).json()["listing"]["stage"] == "SIGNING"
    mine = app("DEMO-B01").get("borrow-requests/").json()["results"][0]
    assert (mine["status"], mine["pledged"]) == ("SIGNING", "200000.00")
    assert code(pledge(lenders[8], listing)) == (409, "listing_full")
    assert messages(listing.request.user) == ["borrow_filled"]
    assert messages(lenders[0].user) == ["pledge_filled"]
    # The others count on it now.
    first = lenders[0].get("pledges/").json()["results"][0]
    assert first["can_cancel"] is False
    cancel = lenders[0].post(f"pledges/{first['id']}/cancel/")
    assert code(cancel) == (409, "cannot_cancel_pledge")
    assert lenders[8].get("listings/").json()["results"] == []


@pytest.mark.django_db(transaction=True)
def test_two_pledges_at_the_same_moment_for_the_last_part(listed, lender):
    listing = listed()
    lenders = [lender(name) for name in LENDERS]
    for sender in lenders[:7]:
        pledge(sender, listing)
    start, answers = Barrier(2), []

    def send(sender, name):
        mine = App(sender.user, name)
        start.wait()
        try:
            answers.append(pledge(mine, listing))
        finally:
            connection.close()

    threads = [Thread(target=send, args=(lenders[i], LENDERS[i])) for i in (7, 8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    won, lost = sorted(answers, key=lambda answer: answer.status_code)
    assert won.status_code == 201
    assert code(lost) == (409, "listing_full")
    assert "already promised" in lost.json()["detail"]
    assert services.left_of(Listing.objects.get()) == 0
    assert BorrowRequest.objects.get().status == "SIGNING"


# --- What lenders see ---


def test_lenders_see_nothing_private(listed, lender):
    listing, prakash = listed(), lender()
    sita = listing.request.user
    detail = prakash.get(f"listings/{listing.pk}/")
    shown = prakash.get("listings/").content.decode() + detail.content.decode()
    shown += pledge(prakash, listing).content.decode() + prakash.get("pledges/").content.decode()
    registration, facts = sita.registration, listing.request.decision.facts
    private = [
        sita.username,
        sita.username[-10:],
        "Sita Demo",
        registration.nid.nid_number,
        registration.personal.district,
        registration.personal.municipality,
        str(listing.request.pk),
        "65000",  # income
        "790",  # credit score
        "40000",  # bank balance
        str(facts["application.burden_pct"]),
        "points",
    ]
    assert [word for word in private if word in shown] == []
    assert detail.json()["first_name"] == "Sita"
    levels = {part["code"]: part["level"] for part in detail.json()["strengths"]}
    assert levels == {
        "R19": "STRONG",
        "R20": "STRONG",
        "R21": "STRONG",
        "R22": "STRONG",
        "R23": "STRONG",
        "R24": "STRONG",
        "R25": "UNKNOWN",  # her first loan here
    }


def test_weak_sides_show_too(listed):
    listing = listed()
    decision = listing.request.decision
    for rule in decision.rules:
        if rule["code"] == "R23":
            rule["points"] = 0
        if rule["code"] == "R21":
            rule["points"] = 6
        if rule["code"] == "R22":
            rule["value"] = None
    levels = {part.code: part.level for part in services.why_this_grade(decision)}
    assert (levels["R23"], levels["R21"], levels["R22"]) == ("WEAK", "FAIR", "UNKNOWN")


def test_filters(listed, lender):
    switch_scenario("CAP_LIFTED", actor=None)
    listed("DEMO-B01"), listed("DEMO-B02"), listed("DEMO-B06", term_months=6, amount=50000)
    prakash = lender()

    def names(query=""):
        rows = prakash.get(f"listings/{query}").json()["results"]
        return {row["first_name"] for row in rows}

    assert names() == {"Sita", "Ramesh", "Maya"}
    assert names("?lowest_grade=A") == {"Sita", "Maya"}
    assert names("?most=150000") == {"Ramesh", "Maya"}
    assert names("?longest=6") == {"Maya"}
    assert names("?lowest_grade=B&most=100000&longest=12") == {"Maya"}
    assert code(prakash.get("listings/?lowest_grade=D")) == (400, "invalid_input")


def test_only_lenders_may_look(listed, app):
    listing = listed()
    sita = app("DEMO-B01")
    for path in ("listings/", f"listings/{listing.pk}/"):
        assert code(sita.get(path)) == (403, "role_missing")
    assert code(pledge(sita, listing)) == (403, "role_missing")


def test_suggestions_fit_the_lend_request(listed, lender, app):
    switch_scenario("CAP_LIFTED", actor=None)
    sita, _, maya = listed("DEMO-B01"), listed("DEMO-B02"), listed("DEMO-B06", term_months=24)
    prakash = lender(lowest_grade="A", longest_term_months=12)
    mine = prakash.get("lend-requests/").json()["results"][0]
    path = f"lend-requests/{mine['id']}/matches/"
    assert [row["id"] for row in prakash.get(path).json()["results"]] == [str(sita.pk)]
    fits = {r["first_name"]: r["fits"] for r in prakash.get("listings/").json()["results"]}
    assert fits == {"Sita": True, "Ramesh": False, "Maya": False}
    assert code(pledge(prakash, maya)) == (409, "does_not_fit")
    assert not Pledge.objects.exists()  # nothing by itself
    pledge(prakash, sita)
    assert prakash.get(path).json()["results"] == []
    assert app("DEMO-L06").get(path).status_code == 404


# --- Limits ---


def test_nobody_lends_to_themselves(listed, app):
    listing = listed()
    set_roles(listing.request.user, ["Borrower", "Lender"], actor=None)
    sita = app("DEMO-B01")
    data = {"amount": 50000, "lowest_grade": "B", "longest_term_months": 24, "consent": True}
    assert sita.post("lend-requests/", data).json()["status"] == "OPEN"
    assert sita.get("listings/").json()["results"] == []
    assert sita.get(f"listings/{listing.pk}/").status_code == 404
    assert code(pledge(sita, listing)) == (403, "own_listing")


@pytest.mark.parametrize(
    ("amount", "changes", "error"),
    [
        ("999.99", {}, "amount_too_low"),
        ("0", {}, "amount_too_low"),
        ("-1", {}, "invalid_input"),
        ("1000.001", {}, "invalid_input"),
        ("25000", {"accepts_risk": False}, "risk_not_accepted"),
    ],
)
def test_wrong_pledges(listed, lender, amount, changes, error):
    assert code(pledge(lender(), listed(), amount, **changes)) == (400, error)
    assert not Pledge.objects.exists()


def test_the_cap_counts_all_loans_of_one_borrower(listed, lender):
    update_settings({("", "max_open_borrow_requests"): "2"}, actor=None)
    first, second = listed(amount="50000"), listed(amount="50000")
    prakash = lender()
    assert pledge(prakash, first, "15000").status_code == 201
    assert code(pledge(prakash, second, "10000.01")) == (400, "borrower_cap")
    assert pledge(prakash, second, "10000").status_code == 201


def test_a_pledge_cannot_be_larger_than_the_lend_request(listed, lender):
    prakash = lender(amount="10000")
    assert code(pledge(prakash, listed(), "10001")) == (400, "lend_request_left")
    assert pledge(prakash, listed("DEMO-B06"), "10000").status_code == 201
    assert status(prakash) == "USED_UP"


def test_one_pledge_per_loan(listed, lender):
    listing, prakash = listed(), lender()
    made = pledge(prakash, listing, "5000").json()
    assert code(pledge(prakash, listing, "5000")) == (409, "already_pledged")
    assert prakash.post(f"pledges/{made['id']}/cancel/").json()["status"] == "CANCELLED"
    assert pledge(prakash, listing, "20000").status_code == 201


def test_no_rest_that_nobody_can_pledge(listed, lender):
    update_settings({("", "lender_cap_per_borrower"): "50000"}, actor=None)
    listing = listed(amount="10500.50")
    first, second = lender("DEMO-L01"), lender("DEMO-L06", amount="1000")
    assert code(pledge(first, listing, "9500.51")) == (400, "small_rest")
    assert code(pledge(first, listing, "10500.51")) == (400, "amount_left")
    assert pledge(first, listing, "9000").status_code == 201
    # NPR 1,500.50 is left. She has 1,000, and would leave 500.50.
    assert code(pledge(second, listing, "1000")) == (409, "small_rest")
    third = lender("DEMO-L07")
    assert pledge(third, listing, "1500.50").json()["listing"]["stage"] == "SIGNING"


def test_used_up_requests_still_count_towards_the_total_cap(listed, lender):
    update_settings({("", "lender_cap_total"): "50000"}, actor=None)
    prakash = lender(amount="25000")
    pledge(prakash, listed())
    assert status(prakash) == "USED_UP"
    assert prakash.get("lend-requests/limits/").json()["max_amount"] == "25000.00"
    assert prakash.lend(amount="25001").json()["status"] == "DECLINED"


def test_a_cancelled_lend_request_keeps_its_pledges(listed, lender):
    prakash = lender()
    pledge(prakash, listed())
    mine = prakash.get("lend-requests/").json()["results"][0]
    prakash.post(f"lend-requests/{mine['id']}/cancel/")
    assert Pledge.objects.get().status == "ACTIVE"
    # Only what is really promised counts now.
    assert prakash.get("lend-requests/limits/").json()["max_amount"] == "975000.00"


def test_the_same_tap_twice_makes_one_pledge(listed, lender):
    listing, prakash = listed(), lender()
    path, data = f"listings/{listing.pk}/pledges/", {"amount": "5000", "accepts_risk": True}
    first, second = (prakash.post(path, data, key="k" * 32) for _ in range(2))
    assert first.json() == second.json()
    assert Pledge.objects.count() == 1


# --- When a loan does not happen ---


def test_a_listing_ends_after_7_days(listed, lender, app):
    listing, prakash = listed(), lender(amount="25000")
    pledge(prakash, listing)
    assert listing.open_until == today() + timedelta(days=7)
    DemoClock.objects.create(date=listing.open_until)
    assert len(prakash.get("listings/").json()["results"]) == 1
    demo_tools.move_clock(actor=None)
    assert BorrowRequest.objects.get().status == "EXPIRED"
    made = Pledge.objects.get()
    assert (made.status, made.ended_on) == ("RETURNED", today())
    request = prakash.get("lend-requests/").json()["results"][0]
    assert (request["status"], request["left"]) == ("OPEN", "25000.00")
    assert messages(prakash.user) == ["pledge_returned"]
    assert messages(listing.request.user) == ["borrow_expired"]
    assert app("DEMO-B01").get("borrow-requests/limits/").json()["can_ask"] is True
    assert code(pledge(prakash, listing)) == (409, "listing_closed")


def test_reading_closes_late_listings_too(listed, app):
    listing = listed()
    DemoClock.objects.create(date=listing.open_until + timedelta(days=1))
    assert app("DEMO-B01").get("borrow-requests/").json()["results"][0]["status"] == "EXPIRED"


def test_a_pledge_that_comes_back_too_late(listed, lender):
    listing = listed()
    prakash = lender(amount="25000")
    LendRequest.objects.update(open_until=today() + timedelta(days=2))
    pledge(prakash, listing)
    DemoClock.objects.create(date=today() + timedelta(days=3))
    assert status(prakash) == "USED_UP"
    los.cancel(BorrowRequest.objects.get())
    assert LendRequest.objects.get().status == "EXPIRED"


@pytest.mark.parametrize("stage", ["LISTED", "SIGNING"])
def test_the_borrower_cancels(listed, lender, app, stage):
    listing = listed("DEMO-B06", amount="25000")
    prakash = lender(amount="25000")
    pledge(prakash, listing, "25000" if stage == "SIGNING" else "20000")
    maya = app("DEMO-B06")
    assert maya.get("borrow-requests/").json()["results"][0]["status"] == stage
    assert maya.post(f"borrow-requests/{listing.request_id}/cancel/").status_code == 200
    assert Pledge.objects.get().status == "RETURNED"
    assert status(prakash) == "OPEN"
    assert messages(prakash.user)[0] == "pledge_returned"


def test_loans_that_may_not_go_on_are_hidden(listed, lender):
    switch_scenario("CAP_LIFTED", actor=None)
    ramesh, sita = listed("DEMO-B02"), listed("DEMO-B01")
    prakash = lender()
    switch_scenario("LEGAL_CAP", actor=None)  # Ramesh pays 13%
    sita.request.user.is_active = False
    sita.request.user.save()
    assert prakash.get("listings/").json()["results"] == []
    for listing in (ramesh, sita):
        assert code(pledge(prakash, listing)) == (409, "listing_closed")


def test_pledges_are_only_mine(listed, lender):
    prakash, hari = lender(), lender("DEMO-L06")
    made = pledge(prakash, listed()).json()
    assert prakash.get(f"pledges/{made['id']}/").json()["id"] == made["id"]
    assert hari.get("pledges/").json()["results"] == []
    assert hari.get(f"pledges/{made['id']}/").status_code == 404
    assert hari.post(f"pledges/{made['id']}/cancel/").status_code == 404


# --- Records ---


def test_pledges_cannot_be_changed_or_deleted(listed, lender):
    prakash = lender()
    made = pledge(prakash, listed()).json()
    for action in (
        lambda: Pledge.objects.update(amount=1),
        lambda: Pledge.objects.all().delete(),
    ):
        with pytest.raises(DatabaseError), transaction.atomic():
            action()
    prakash.post(f"pledges/{made['id']}/cancel/")
    with pytest.raises(DatabaseError), transaction.atomic():
        Pledge.objects.update(status="ACTIVE")
    lines = AuditLog.objects.filter(action="pledge.status")
    assert [line.new_value for line in lines] == ["CANCELLED", "ACTIVE"]


def test_reset_clears_demo_people_and_frees_others(listed, lender):
    """Hari stands for someone who is no demo person."""
    listing = listed("DEMO-B06", amount="30000")
    hari, prakash = lender("DEMO-L06", amount="20000"), lender()
    pledge(hari, listing, "20000")
    pledge(prakash, listing, "10000")
    assert BorrowRequest.objects.get().status == "SIGNING"
    demo_people = get_user_model().objects.filter(mock_person__isnull=False)
    services.forget_market(demo_people.exclude(pk=hari.user.pk))
    assert not Pledge.objects.exists()
    assert not Listing.objects.exists()
    assert LendRequest.objects.get(user=hari.user).status == "OPEN"


def test_reset_ends_a_full_loan_of_someone_else(listed, lender):
    listing = listed("DEMO-B06", amount="25000")
    prakash = lender()
    pledge(prakash, listing)
    services.forget_market(get_user_model().objects.filter(pk=prakash.user.pk))
    assert BorrowRequest.objects.get().status == "EXPIRED"
    assert Listing.objects.exists()


def test_reset_demo(listed, lender):
    pledge(lender(), listed())
    demo_tools.reset_demo(actor=None)
    for model in (Pledge, Listing, BorrowRequest, LendRequest):
        assert not model.objects.exists()


def test_amounts_are_exact(listed, lender):
    listing = listed(amount="10000.10")
    for name, amount in (("DEMO-L01", "3333.37"), ("DEMO-L06", "3333.36"), ("DEMO-L07", "3333.37")):
        assert pledge(lender(name), listing, amount).status_code == 201
    assert services.pledged(Listing.objects.get()) == Decimal("10000.10")
    assert BorrowRequest.objects.get().status == "SIGNING"
