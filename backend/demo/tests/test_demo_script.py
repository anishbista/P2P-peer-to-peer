"""docs/DEMO_SCRIPT.md as a test: the same clicks, twice, with "Reset demo" in between.

Change the script and this test together.
"""

import re
from datetime import date
from decimal import Decimal

import pytest

from agreements.models import Agreement
from agreements.tests.conftest import sign
from core.clock import today
from core.exceptions import DomainError
from core.models import AuditLog
from demo import helpers, people
from demo import services as demo_tools
from integrations.models import MockPayment, MockPerson
from los.models import BorrowRequest, LendRequest
from los.tests.conftest import App
from market.models import Pledge
from money.services import work
from money.tests.conftest import add_account
from recovery.models import WriteOff

from .conftest import World, everything_is_right, only_listing, send, total

D = Decimal


@pytest.fixture
def ready(world, monkeypatch):
    """The demo people as "Reset demo" leaves them, without the crowd."""
    stories = [p for p in people.demo_people() if p.code.startswith("DEMO-")]
    monkeypatch.setattr(demo_tools, "demo_people", lambda: stories)
    demo_tools.load_demo()
    return world


def app(code) -> App:
    """Log in as this demo person. The token goes with every reset."""
    return App(MockPerson.objects.get(code=code).user, code)


def the_script(world: World):
    admin = world.admin
    # Before the audience comes
    assert "Maya's loan is paid out" in admin.press("demo-maya")
    # 1. Sita asks for a loan
    sita = app("DEMO-B01")
    preview = sita.post("borrow-requests/preview/", {"amount": "200000", "term_months": 12}).json()
    assert (preview["monthly_amount"], preview["fee"]) == ("17583.18", "4000.00")
    request = sita.borrow().json()
    assert (request["status"], request["grade"]) == ("LISTED", "A")
    # 2. Prakash lends
    prakash = app("DEMO-L01")
    assert prakash.lend().json()["status"] == "OPEN"
    listing = only_listing(prakash)
    path = f"listings/{listing['id']}/pledges/"
    assert prakash.post(path, {"amount": "30000", "accepts_risk": True}).status_code == 400
    assert prakash.post(path, {"amount": "25000", "accepts_risk": True}).status_code == 201
    # 3. The others follow
    assert admin.press("demo-lenders") == "The other lenders: 7 pledged."
    agreement = Agreement.objects.get(request=request["id"])
    assert sign(prakash, agreement).status_code == 200
    assert admin.press("demo-lenders") == "The other lenders: 7 signed the agreement."
    # 4. Sita signs and pays the fee
    assert sign(sita, agreement).status_code == 200
    fee = f"borrow-requests/{request['id']}/pay-fee/"
    assert sita.post(fee).json()["code"] == "payment_account_needed"  # the app asks for it now
    add_account(sita)
    assert sita.post(fee).status_code == 200
    work()
    assert admin.press("demo-lenders") == "The other lenders: 7 sent their money."
    send(prakash)
    assert sita.get(f"borrow-requests/{request['id']}/").json()["status"] == "PAID_OUT"
    # 5. Time passes
    for _ in range(7):
        world.next_month()
    for _ in range(2):  # three months with a February in them have less than 91 days
        if app("DEMO-B06").get("loans/").json()["results"][0]["status"] == "LATE":
            assert admin.press("demo-clock", step="day") == "The date moved by a day."
    page = admin.open("dashboard")
    assert "All good" in page
    assert "50.0%" in page
    assert prakash.get("lender/portfolio/").json()["totals"]["late"] == "0.00"
    # 6. Maya's loan is given up by two people
    loan = app("DEMO-B06").get("loans/").json()["results"][0]
    assert loan["status"] == "DEFAULTED"
    admin.press("late-ask", loan["id"], reason="No payment for three months")
    approve = ("late-approve", loan["id"], WriteOff.objects.get().pk)
    assert "Another person" in admin.press(*approve, amount="75925.71")
    assert "Written off" in world.finance.press(*approve, amount="75925.71")
    hari = app("DEMO-L06")
    assert abs(total([hari], "lost") - D("18981.43")) <= D("0.01")
    everything_is_right(world)


def test_the_script_works_twice_in_a_row(ready):
    for _ in range(2):
        the_script(ready)
        assert "back at the start" in ready.admin.press("demo-reset")
        assert not BorrowRequest.objects.exists()
    actions = AuditLog.objects.filter(action="demo.helpers")
    assert actions.count() == 2 * 4


def test_the_script_works_in_autumn_too(ready, monkeypatch):
    """Found by someone who followed the docs: from August to October, Maya is only 90 days late
    after seven months, so she could not be written off."""
    monkeypatch.setattr("django.utils.timezone.localdate", lambda *args: date(2027, 10, 24))
    the_script(ready)
    assert today() > date(2028, 5, 24)  # the extra days were needed


# --- The two buttons ---


def test_mayas_loan_goes_on_where_it_stopped(ready, fail):
    fail("bank", "no_reply")  # the bank also belongs to the checks of a request
    with pytest.raises(DomainError) as error:
        helpers.prepare_maya(actor=None)
    assert error.value.code == "not_approved"
    fail("bank", "late")  # her fee arrives tomorrow
    with pytest.raises(DomainError) as error:
        helpers.prepare_maya(actor=None)
    assert error.value.code == "demo_stuck"
    assert BorrowRequest.objects.get().status == "FUNDING"
    fail("bank", "")
    MockPayment.objects.update(message_on=today())
    helpers.prepare_maya(actor=None)
    assert BorrowRequest.objects.get().status == "PAID_OUT"
    with pytest.raises(DomainError) as error:
        helpers.prepare_maya(actor=None)
    assert error.value.code == "nothing_to_do"


def test_mayas_loan_when_a_transfer_fails(ready, fail):
    fail("bank", "failed")
    with pytest.raises(DomainError) as error:
        helpers.prepare_maya(actor=None)
    assert error.value.code == "demo_stuck"
    fail("bank", "")
    helpers.prepare_maya(actor=None)  # she asks again
    assert BorrowRequest.objects.filter(status="PAID_OUT").count() == 1


def test_the_helpers_never_play_prakash_or_break_a_rule(ready):
    with pytest.raises(DomainError) as error:
        helpers.let_lenders_act(actor=None)
    assert error.value.code == "nothing_to_do"
    app("DEMO-B01").borrow()
    assert helpers.let_lenders_act(actor=None).pledged == 7
    assert BorrowRequest.objects.get().status == "LISTED"  # one part is left for Prakash
    assert set(Pledge.objects.values_list("amount", flat=True)) == {25000}
    lenders = {pledge.lender.mock_person.code for pledge in Pledge.objects.all()}
    assert lenders == set(helpers.LENDERS)
    with pytest.raises(DomainError):
        helpers.let_lenders_act(actor=None)
    assert LendRequest.objects.count() == 7


def test_only_an_admin_and_only_in_the_demo(ready, settings):
    page = ready.admin.open("demo")
    assert len(re.findall("Prepare Maya|Let the other lenders act", page)) == 2
    for name in ("demo-maya", "demo-lenders"):
        address = f"/portal/demo/{name.removeprefix('demo-')}/"
        assert ready.finance.browser.post(address).status_code == 403
    settings.DEMO_TOOLS = False
    for act in (helpers.prepare_maya, helpers.let_lenders_act):
        with pytest.raises(DomainError) as error:
            act(actor=None)
        assert error.value.code == "demo_only"
