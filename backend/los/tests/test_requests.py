from datetime import timedelta
from decimal import Decimal
from threading import Barrier, Thread

import pytest
from django.db import DatabaseError, connection, transaction
from rest_framework.test import APIClient

from cde.models import Decision
from core.clock import today
from core.exceptions import DomainError
from core.models import AuditLog, DemoClock
from core.services import set_roles, switch_scenario, update_settings
from demo import services as demo_tools
from integrations.models import Consent, ServiceCall
from los import services
from los.models import BorrowRequest, LendRequest, StatusChange
from portal import services as portal

from .conftest import SEED, App

BORROWERS = [row["id"] for row in SEED["borrowers"] if row["id"] != "DEMO-B05"]


def codes(answer):
    return [reason["code"] for reason in answer["reasons"]]


# --- The last table of docs/LOS.md ---


@pytest.mark.parametrize("scenario", ["LEGAL_CAP", "CAP_LIFTED"])
@pytest.mark.parametrize("code", BORROWERS)
def test_demo_borrowers_get_their_status(app, code, scenario):
    switch_scenario(scenario, actor=None)
    sender = app(code)
    expected = sender.row["expected"][scenario]
    response = sender.borrow()
    assert response.status_code == 201, response.content
    answer = response.json()
    assert answer["status"] == expected["los_status"]
    assert answer["grade"] == expected["grade"]
    failed = [*expected["failed_stop"], *expected["failed_review"]]
    assert codes(answer) == failed + (["AMOUNT"] if code == "DEMO-B07" else [])
    limit = expected["approved_limit"]
    assert answer["approved_limit"] == (None if limit is None else f"{limit}.00")
    if expected["offered_rate_pct"] is not None:
        assert Decimal(answer["rate_pct"]) == expected["offered_rate_pct"]
    else:
        assert Decimal(answer["monthly_amount"]) == expected["instalment_at_max_rate"]


@pytest.mark.parametrize("code", [row["id"] for row in SEED["lenders"]])
def test_demo_lenders_get_their_status(app, code):
    sender = app(code)
    expected = sender.row["expected"]
    answer = sender.lend().json()
    assert answer["status"] == expected["status"]
    assert codes(answer) == [*expected["failed_stop"], *expected["failed_review"]]
    request = LendRequest.objects.get()
    assert [check["code"] for check in request.checks] == ["L1", "L2", "L3", "L4", "L5"]
    assert (request.open_until is not None) == (expected["status"] == "OPEN")


def test_kiran_cannot_ask(app):
    response = app("DEMO-B05").borrow()
    assert (response.status_code, response.json()["code"]) == (403, "not_approved")
    assert not BorrowRequest.objects.exists()
    assert not ServiceCall.objects.exclude(service="national_id").exists()


def test_sita_from_preview_to_approved(app):
    sita = app("DEMO-B01")
    preview = sita.post("borrow-requests/preview/", {"amount": "200000", "term_months": 12}).json()
    assert (preview["monthly_amount"], preview["fee"]) == ("17583.18", "4000.00")
    assert (preview["rate_pct"], len(preview["instalments"])) == ("10.00", 12)
    assert not Consent.objects.exclude(service="national_id").exists()  # a preview checks nobody

    answer = sita.borrow().json()
    assert answer["status"] == "LISTED"
    assert (answer["monthly_amount"], answer["fee"]) == ("17583.18", "4000.00")
    assert answer["approved_limit"] == "295000.00"
    assert "points" not in str(answer)
    history = StatusChange.objects.filter(borrow_request=answer["id"])
    assert [(h.old, h.new, h.actor) for h in history] == [
        ("", "SUBMITTED", f"App user {sita.user.pk}"),
        ("SUBMITTED", "LISTED", "System"),
    ]
    lines = AuditLog.objects.filter(action="borrow.status")
    assert [line.new_value for line in lines] == ["LISTED", "SUBMITTED"]
    assert "Home repair" not in str(list(lines.values()))
    request = BorrowRequest.objects.get()
    assert {c.service for c in request.consents.all()} == {"bureau", "income", "bank"}


def test_ramesh_after_the_scenario_switch(app):
    ramesh = app("DEMO-B02")
    first = ramesh.borrow().json()
    assert (first["status"], codes(first)) == ("DECLINED", ["R04"])
    assert first["reasons"][0]["limits"] == ["721"]
    switch_scenario("CAP_LIFTED", actor=None)
    second = ramesh.borrow().json()  # a declined request is not open, so he may ask again
    assert (second["status"], second["rate_pct"]) == ("LISTED", "13.00")
    # The preview was at 15%; the offer is lower.
    assert Decimal(second["monthly_amount"]) < Decimal("13538.75")


# --- Limits, checked without the app ---


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"amount": "500000.01"}, "amount_too_high"),
        ({"amount": "9999.99"}, "amount_too_low"),
        ({"amount": "-5"}, "invalid_input"),
        ({"amount": "1.234"}, "invalid_input"),
        ({"term_months": 2}, "term_not_allowed"),
        ({"term_months": 37}, "term_not_allowed"),
        ({"purpose": "  "}, "invalid_input"),
        ({"consent": False}, "consent_required"),
    ],
)
def test_borrow_limits_in_the_api(app, changes, code):
    response = app("DEMO-B01").borrow(**changes)
    assert response.status_code == 400
    assert response.json()["code"] == code
    assert not BorrowRequest.objects.exists()


@pytest.mark.parametrize(
    ("changes", "code"),
    [
        ({"amount": "999.99"}, "amount_too_low"),
        ({"longest_term_months": 37}, "term_not_allowed"),
        ({"lowest_grade": "D"}, "invalid_input"),
        ({"consent": False}, "consent_required"),
    ],
)
def test_lend_limits_in_the_api(app, changes, code):
    response = app("DEMO-L01").lend(**changes)
    assert (response.status_code, response.json()["code"]) == (400, code)
    assert not LendRequest.objects.exists()


def test_the_cap_depends_on_the_income_source(app):
    sita = app("DEMO-B01")
    assert sita.get("borrow-requests/limits/").json()["max_amount"] == "500000.00"
    income = sita.user.registration.income
    income.source = "agriculture"
    income.save()
    assert sita.get("borrow-requests/limits/").json()["max_amount"] == "200000.00"
    assert sita.borrow(amount="200001").json()["code"] == "amount_too_high"


def test_role_is_needed(app):
    sita, prakash = app("DEMO-B01"), app("DEMO-L01")
    assert prakash.get("borrow-requests/limits/").json()["code"] == "role_missing"
    response = sita.post("lend-requests/", prakash.row["lend_request"] | {"consent": True})
    assert (response.status_code, response.json()["code"]) == (403, "role_missing")


# --- More than one request ---


def test_one_open_borrow_request_at_a_time(app):
    sita = app("DEMO-B01")
    first = sita.borrow(amount="50000").json()
    second = sita.borrow(amount="50000")
    assert (second.status_code, second.json()["code"]) == (409, "too_many_requests")
    assert sita.get("borrow-requests/limits/").json()["can_ask"] is False
    sita.post(f"borrow-requests/{first['id']}/cancel/")
    assert sita.borrow(amount="50000").status_code == 201


def test_an_admin_can_allow_more_and_they_count_together(app):
    update_settings({("", "max_open_borrow_requests"): "3"}, actor=None)
    sita = app("DEMO-B01")
    assert sita.borrow().json()["status"] == "LISTED"
    assert sita.get("borrow-requests/limits/").json()["max_amount"] == "300000.00"
    assert sita.borrow(amount="300001").json()["code"] == "amount_too_high"
    # Alone 200,000 is fine for her. Together the instalments are 54% of her income.
    second = sita.borrow(amount="200000").json()
    assert (second["status"], codes(second)) == ("DECLINED", ["R09", "R13"])
    facts = Decision.objects.first().facts
    assert facts["platform.open_requests"] == "200000.00"
    assert facts["application.burden_pct"] == "54.10"
    third = sita.borrow(amount="50000").json()
    assert (third["status"], third["approved_limit"]) == ("LISTED", "95000.00")


def test_lend_requests_add_up(app):
    prakash = app("DEMO-L01")
    for _ in range(3):
        assert prakash.lend(amount="300000").json()["status"] == "OPEN"
    assert prakash.get("lend-requests/limits/").json()["max_amount"] == "100000.00"
    over = prakash.lend(amount="100001").json()
    assert (over["status"], codes(over)) == ("DECLINED", ["L2"])
    assert prakash.lend(amount="100000").json()["status"] == "OPEN"


def test_the_same_tap_twice_makes_one_request(app):
    sita = app("DEMO-B01")
    body = sita.row["application"] | {"consent": True}
    first, second = (sita.post("borrow-requests/", body, key="k" * 32) for _ in range(2))
    assert first.json() == second.json()
    assert BorrowRequest.objects.count() == 1
    without_key = sita.client.post("/api/borrow-requests/", body, format="json")
    assert without_key.json()["code"] == "idempotency_key_required"


@pytest.mark.django_db(transaction=True)
def test_two_requests_at_the_same_moment(app):
    sita, start, answers = app("DEMO-B01"), Barrier(2), []

    def send():
        sender = App(sita.user, "DEMO-B01")
        start.wait()
        try:
            answers.append(sender.borrow().status_code)
        finally:
            connection.close()

    threads = [Thread(target=send) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(answers) == [201, 409]
    assert BorrowRequest.objects.count() == 1


# --- Staff only when needed ---


def test_always_sends_everyone_to_staff(app):
    update_settings(
        {("", "borrow_approval_mode"): "ALWAYS", ("", "lend_approval_mode"): "ALWAYS"}, actor=None
    )
    borrow, lend = app("DEMO-B01").borrow().json(), app("DEMO-L01").lend().json()
    assert (borrow["status"], codes(borrow)) == ("IN_REVIEW", ["ALWAYS"])
    assert (lend["status"], codes(lend)) == ("IN_REVIEW", ["ALWAYS"])
    assert app("DEMO-B02").borrow().json()["status"] == "DECLINED"


# --- A service that does not answer ---


@pytest.mark.parametrize("service", ["bureau", "income", "bank"])
def test_an_outage_keeps_the_request_unfinished(app, fail, service):
    sita = app("DEMO-B01")
    fail(service, "no_reply")
    response = sita.borrow()
    answer = response.json()
    assert (response.status_code, answer["status"], answer["reasons"]) == (201, "SUBMITTED", [])
    assert ServiceCall.objects.filter(service=service, outcome="no_reply").exists()
    path = f"borrow-requests/{answer['id']}/retry/"
    assert sita.post(path).json()["status"] == "SUBMITTED"
    fail(service, "")
    assert sita.post(path).json()["status"] == "LISTED"
    assert sita.post(path).json()["code"] == "move_not_allowed"
    assert Decision.objects.count() == 1


def test_an_unfinished_request_can_be_cancelled(app, fail):
    fail("bank", "no_reply")
    prakash = app("DEMO-L01")
    answer = prakash.lend().json()
    assert answer["status"] == "SUBMITTED"
    assert prakash.post(f"lend-requests/{answer['id']}/cancel/").json()["status"] == "CANCELLED"
    fail("bank", "")
    retry = prakash.post(f"lend-requests/{answer['id']}/retry/")
    assert (retry.status_code, retry.json()["code"]) == (409, "move_not_allowed")


def test_no_preview_while_mifos_is_down(app, fail):
    fail("mifos", "no_reply")
    response = app("DEMO-B01").post(
        "borrow-requests/preview/", {"amount": "200000", "term_months": 12}
    )
    assert (response.status_code, response.json()["code"]) == (503, "mifos_unavailable")


# --- Reading, cancelling, expiring ---


def test_my_requests_are_only_mine(app):
    sita, maya = app("DEMO-B01"), app("DEMO-B06")
    mine = sita.borrow().json()
    assert sita.get("borrow-requests/").json()["results"] == [mine]
    assert sita.get(f"borrow-requests/{mine['id']}/").json() == mine
    assert maya.get("borrow-requests/").json()["results"] == []
    assert maya.get(f"borrow-requests/{mine['id']}/").status_code == 404
    assert maya.post(f"borrow-requests/{mine['id']}/cancel/").status_code == 404
    assert APIClient().get("/api/borrow-requests/").status_code == 401


def test_cancel_once(app):
    sita = app("DEMO-B01")
    path = f"borrow-requests/{sita.borrow().json()['id']}/cancel/"
    answer = sita.post(path).json()
    assert (answer["status"], answer["can_cancel"]) == ("CANCELLED", False)
    again = sita.post(path)
    assert (again.status_code, again.json()["code"]) == (409, "cannot_cancel")


def test_an_open_lend_request_ends_after_30_days(app):
    prakash = app("DEMO-L01")
    mine = prakash.lend().json()
    assert mine["open_until"] == str(today() + timedelta(days=30))
    DemoClock.objects.create(date=today() + timedelta(days=30))
    assert prakash.get(f"lend-requests/{mine['id']}/").json()["status"] == "OPEN"
    demo_tools.move_clock(actor=None)
    assert LendRequest.objects.get().status == "EXPIRED"
    assert prakash.get("lend-requests/limits/").json()["max_amount"] == "1000000.00"


# --- The one function for every change ---


@pytest.mark.parametrize("Model", [BorrowRequest, LendRequest])
def test_only_moves_from_the_table_are_allowed(app, Model):
    sender = app("DEMO-B01" if Model is BorrowRequest else "DEMO-L01")
    (sender.borrow if Model is BorrowRequest else sender.lend)()
    request = Model.objects.get()
    for old in Model.Status:
        for new in Model.Status:
            Model.objects.update(status=old)
            if (old, new) == ("SIGNING", "FUNDING"):
                # Allowed, but here nobody has signed: see agreements/tests.
                with pytest.raises(DomainError) as error:
                    services.move(request, new)
                assert error.value.code == "signatures_missing"
            elif new in Model.MOVES.get(old, set()):
                services.move(request, new)
                assert Model.objects.get().status == new
            else:
                with pytest.raises(DomainError) as error:
                    services.move(request, new)
                assert error.value.code == "move_not_allowed"
                assert Model.objects.get().status == old


def test_history_cannot_be_changed(app):
    app("DEMO-B01").borrow()
    for action in (
        lambda: StatusChange.objects.update(note="x"),
        lambda: StatusChange.objects.all().delete(),
    ):
        with pytest.raises(DatabaseError), transaction.atomic():
            action()


def test_users_with_a_request_stay_and_reset_clears_demo_people(app):
    sita, prakash = app("DEMO-B01"), app("DEMO-L01")
    sita.borrow()
    prakash.lend()  # no decision: only the request keeps him
    for sender in (sita, prakash):
        with pytest.raises(DomainError) as error:
            portal.delete_user(sender.user.registration, actor=None)
        assert error.value.code == "has_lending_records"
    demo_tools.reset_demo(actor=None)
    for model in (BorrowRequest, LendRequest, StatusChange, Decision):
        assert not model.objects.exists()
    assert AuditLog.objects.filter(action="borrow.status").count() == 2


def test_a_user_without_the_role_any_more_keeps_their_list(app):
    sita = app("DEMO-B01")
    mine = sita.borrow().json()
    set_roles(sita.user, ["Lender"], actor=None)
    assert sita.get("borrow-requests/").json()["results"] == [mine]
    assert sita.post(f"borrow-requests/{mine['id']}/cancel/").json()["status"] == "CANCELLED"


@pytest.mark.parametrize(
    "purpose", ["Call 9841234567", "Call 984-123 45 67", "फोन ९८४१२३४५६७", "ID 123.456.7"]
)
def test_the_purpose_cannot_hold_a_phone_number(app, purpose):
    response = app("DEMO-B01").borrow(purpose=purpose)
    assert (response.status_code, response.json()["code"]) == (400, "purpose_number")
    assert not BorrowRequest.objects.exists()


def test_a_purpose_can_hold_small_numbers(app):
    assert app("DEMO-B01").borrow(purpose="2 goats and 15 hens").json()["status"] == "LISTED"
