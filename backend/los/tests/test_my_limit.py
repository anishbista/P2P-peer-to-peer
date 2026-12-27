""" "Check my limit": what a borrower can see about themselves before they ask for a loan."""

from datetime import timedelta
from decimal import Decimal

import pytest

from cde.models import Decision
from core.clock import today
from core.models import DemoClock
from core.services import set_roles, switch_scenario, update_settings
from demo import services as demo_tools
from integrations.models import Consent, MockFailure, ServiceCall
from los.models import BorrowRequest, LimitCheck

PATH = "borrow-requests/my-limit/"


def check(sender):
    response = sender.post(PATH, {"consent": True})
    assert response.status_code == 201, response.content
    return response.json()["limit"]


def shown(sender):
    response = sender.get(PATH)
    assert response.status_code == 200, response.content
    return response.json()["limit"]


def codes(limit):
    return [reason["code"] for reason in limit["reasons"]]


def test_nothing_is_checked_before_the_person_agrees(app):
    sita = app("DEMO-B01")
    assert shown(sita) is None
    refused = sita.post(PATH, {"consent": False})
    assert (refused.status_code, refused.json()["code"]) == (400, "consent_required")
    assert not LimitCheck.objects.exists()
    assert not ServiceCall.objects.exclude(service="national_id").exists()


def test_sita_sees_the_same_limit_as_after_an_approved_request(app):
    sita = app("DEMO-B01")
    limit = check(sita)
    assert limit == shown(sita)
    assert limit["outcome"] == "READY"
    assert (limit["min_amount"], limit["max_amount"]) == ("10000.00", "295000.00")
    assert (limit["score"], limit["best_score"], limit["grade"]) == (790, 960, "A")
    assert (limit["term_months"], limit["monthly_room"]) == (12, "26000.00")
    assert limit["reasons"] == []
    assert limit["checked_on"] == str(today())
    assert limit["valid_until"] == str(today() + timedelta(days=30))
    # No loan was asked for, and the points stay with staff.
    assert not BorrowRequest.objects.exists()
    assert "points" not in str(limit)
    assert not {"R20", "R23"} & {part["code"] for part in limit["strengths"]}
    checks = Consent.objects.exclude(service="national_id")
    assert {consent.service for consent in checks} == {"bureau", "income", "bank"}
    assert sita.borrow().json()["approved_limit"] == limit["max_amount"]


def test_ramesh_learns_it_before_he_asks(app):
    ramesh = app("DEMO-B02")
    limit = check(ramesh)
    assert (limit["outcome"], limit["max_amount"], limit["score"]) == ("NOT_NOW", None, 610)
    assert codes(limit) == ["R04"]
    assert limit["reasons"][0]["limits"] == ["721"]
    # Another scenario has other limits, so the old answer is not shown any more.
    switch_scenario("CAP_LIFTED", actor=None)
    assert shown(ramesh) is None
    assert check(ramesh)["max_amount"] == "243000.00"


def test_anita_without_history_sees_the_starter_limit(app):
    limit = check(app("DEMO-B03"))
    assert (limit["outcome"], limit["max_amount"]) == ("TEAM_CHECKS", "50000.00")
    assert (limit["score"], limit["grade"]) == (None, "NEW")
    assert "R12" in codes(limit)


def test_an_open_request_lowers_the_limit_without_a_new_check(app):
    nirmala = app("DEMO-B07")
    before = Decimal(check(nirmala)["max_amount"])
    calls = ServiceCall.objects.count()
    nirmala.borrow(amount="100000", term_months=12)
    asked = ServiceCall.objects.count()
    after = shown(nirmala)
    assert before - Decimal(after["max_amount"]) >= 100000
    assert asked - calls == 3 and ServiceCall.objects.count() == asked
    assert Decision.objects.count() == 2  # looking again saves nothing


def test_a_full_limit_says_so(app):
    maya = app("DEMO-B06")
    check(maya)
    row = BorrowRequest(user=maya.user, amount=500000, asked_amount=500000, term_months=12)
    row.purpose, row.fee, row.asked_on, row.monthly_amount = "x", 1, today(), Decimal(1)
    row.save()
    limit = shown(maya)
    assert (limit["outcome"], limit["max_amount"]) == ("NOT_NOW", None)
    assert codes(limit) == ["R06"]


def test_no_room_in_the_income_is_not_an_error(app):
    sita = app("DEMO-B01")
    check(sita)
    row = BorrowRequest(user=sita.user, amount=10000, asked_amount=10000, term_months=12)
    row.purpose, row.fee, row.asked_on, row.monthly_amount = "x", 1, today(), Decimal(90000)
    row.save()
    limit = shown(sita)
    assert (limit["outcome"], limit["max_amount"]) == ("NOT_NOW", None)
    assert limit["monthly_room"] == "0.00"


def test_the_check_ends_after_30_days(app):
    sita = app("DEMO-B01")
    check(sita)
    day = today()
    DemoClock.objects.update_or_create(pk=1, defaults={"date": day + timedelta(days=30)})
    assert shown(sita) is not None
    DemoClock.objects.update_or_create(pk=1, defaults={"date": day + timedelta(days=31)})
    assert shown(sita) is None


def test_when_staff_check_everything_the_limit_says_it(app):
    sita = app("DEMO-B01")
    check(sita)
    update_settings({("", "borrow_approval_mode"): "ALWAYS"}, actor=None)
    limit = shown(sita)
    assert (limit["outcome"], codes(limit)) == ("TEAM_CHECKS", ["ALWAYS"])
    assert limit["max_amount"] == "295000.00"


@pytest.mark.parametrize("service", ["bureau", "mifos"])
def test_no_answer_is_no_result(app, service):
    MockFailure.objects.create(service=service, failure="no_reply")
    sita = app("DEMO-B01")
    response = sita.post(PATH, {"consent": True})
    assert response.status_code == 503
    assert not Decision.objects.exists()
    assert ServiceCall.objects.filter(service="bureau").exists()  # the try is on record
    MockFailure.objects.all().delete()
    assert check(sita)["outcome"] == "READY"


def test_only_approved_borrowers_and_only_their_own(app):
    refused = app("DEMO-B05").post(PATH, {"consent": True})
    assert (refused.status_code, refused.json()["code"]) == (403, "not_approved")
    lender = app("DEMO-L01")
    assert lender.get(PATH).json()["code"] == "role_missing"
    assert lender.post(PATH, {"consent": True}).json()["code"] == "role_missing"
    check(app("DEMO-B01"))
    assert shown(app("DEMO-B02")) is None
    set_roles(app("DEMO-B01").user, [], actor=None)
    assert app("DEMO-B01").get(PATH).status_code == 403


def test_reset_demo_forgets_the_check(app):
    check(app("DEMO-B01"))
    demo_tools.reset_demo(actor=None)
    assert not LimitCheck.objects.exists()
