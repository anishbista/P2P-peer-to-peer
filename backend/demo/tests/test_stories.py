"""Step 14: every demo story from seed/demo_people.json, from the sign-up to its end.

Borrowers and lenders use only the API, as the app does. Staff use only the portal.
"""

from decimal import Decimal

from loans.models import Loan
from los.models import BorrowRequest, LendRequest
from los.tests.conftest import ROWS
from money.tests.conftest import add_account
from recovery.models import WriteOff

from .conftest import (
    everything_is_right,
    only_listing,
    pledge_what_fits,
    send,
    sign_up,
    step,
    total,
)

D = Decimal
NORMAL = [f"DEMO-L{number:02d}" for number in range(6, 13)]
# {test: whose story it tells}. The last test checks that nobody is missing.
STORIES = {}


def story(*codes):
    def keep(test):
        STORIES[test.__name__] = codes
        return test

    return keep


def expected(code, scenario="LEGAL_CAP"):
    return ROWS[code]["expected"][scenario]["los_status"]


def pay_month_by_month(world, borrower, months):
    for _ in range(months):
        assert borrower.get("loans/").json()["results"][0]["status"] == "ACTIVE"
        world.next_month()
    (loan,) = borrower.get("loans/").json()["results"]
    assert (loan["status"], loan["left"]) == ("CLOSED", "0.00")
    return loan


@story("DEMO-B01", "DEMO-L01", *NORMAL)
def test_sita_prakash_and_the_normal_lenders(world):
    """The happy path. Prakash first tries to lend her too much."""
    sita, prakash, *others = world.join_all(["DEMO-B01", "DEMO-L01", *NORMAL])
    assert sita.borrow().json()["status"] == expected("DEMO-B01") == "LISTED"
    for lender in (prakash, *others):
        assert lender.lend().json()["status"] == "OPEN"
    listing = only_listing(prakash)
    too_much = {"amount": "30000", "accepts_risk": True}
    refused = prakash.post(f"listings/{listing['id']}/pledges/", too_much)
    assert refused.status_code == 400
    assert "at most NPR 25,000 to one borrower" in refused.json()["detail"]
    loan = world.fund(sita, [prakash, *others])
    assert (loan["status"], loan["amount"]) == ("ACTIVE", "200000.00")
    loan = pay_month_by_month(world, sita, 12)
    assert total([prakash, *others], "received") == D(loan["paid"]) == D("210998.15")
    assert total([prakash, *others], "lost") == 0
    everything_is_right(world)


@story("DEMO-B02")
def test_ramesh_needs_the_other_scenario(world):
    ramesh, *lenders = world.join_all(["DEMO-B02", *NORMAL[:6]])
    first = ramesh.borrow().json()
    assert first["status"] == expected("DEMO-B02") == "DECLINED"
    assert first["reasons"]
    assert world.admin.press("scenario", scenario="CAP_LIFTED").startswith("Scenario saved")
    assert ramesh.borrow().json()["status"] == expected("DEMO-B02", "CAP_LIFTED") == "LISTED"
    for lender in lenders:
        assert lender.lend().json()["status"] == "OPEN"
    assert world.fund(ramesh, lenders)["rate_pct"] == "13.00"
    loan = pay_month_by_month(world, ramesh, 12)
    assert total(lenders, "received") == D(loan["paid"]) > 150000
    everything_is_right(world)


@story("DEMO-B03")
def test_anita_is_approved_by_staff(world):
    anita, *lenders = world.join_all(["DEMO-B03", *NORMAL[:2]])
    request = anita.borrow().json()
    assert request["status"] == expected("DEMO-B03") == "IN_REVIEW"
    assert "Anita Demo" in world.reviewer.open("requests")
    about = ("borrow", request["id"])
    said = world.reviewer.press("request-approve", *about, amount="50000", reason="Has a job")
    assert "Approved" in said
    for lender in lenders:
        assert lender.lend(lowest_grade="NEW").json()["status"] == "OPEN"
    world.fund(anita, lenders)
    loan = pay_month_by_month(world, anita, 12)
    assert total(lenders, "received") == D(loan["paid"])
    everything_is_right(world)


@story("DEMO-B04")
def test_bikash_is_declined_with_the_reason(world):
    bikash = world.join("DEMO-B04")
    request = bikash.borrow().json()
    assert request["status"] == expected("DEMO-B04") == "DECLINED"
    assert any("blacklist" in reason["text"].lower() for reason in request["reasons"])
    assert not Loan.objects.exists()


@story("DEMO-B05")
def test_kiran_is_stopped_at_the_id_check(world):
    from demo.services import _id_card

    client, person, user = sign_up("DEMO-B05")
    card = _id_card(person) | {"consent": True}
    answer = step(client, "put", "nid/confirm/", card, status=400)
    assert answer["code"] == "nid_mismatch"
    # He cannot go on, staff cannot approve him, and no lending page opens for him.
    step(client, "post", "submit/", {"declaration_accepted": True}, status=409)
    assert "Approved" not in world.reviewer.press("user-approve", user.registration.pk)
    ask = ROWS["DEMO-B05"]["application"] | {"consent": True}
    headers = {"Idempotency-Key": "k" * 20}
    answer = client.post("/api/borrow-requests/", ask, format="json", headers=headers)
    assert answer.status_code == 403
    assert not BorrowRequest.objects.exists()


@story("DEMO-B06")
def test_maya_stops_paying(world):
    maya, *lenders = world.join_all(["DEMO-B06", *NORMAL[:4]])
    assert maya.borrow().json()["status"] == expected("DEMO-B06") == "LISTED"
    for lender in lenders:
        lender.lend()
    loan = world.fund(maya, lenders)
    seen = []
    for _ in range(7):
        world.next_month()
        seen.append(maya.get(f"loans/{loan['id']}/").json()["status"])
    assert seen == ["ACTIVE"] * 4 + ["LATE"] * 2 + ["DEFAULTED"]
    assert "Maya Demo" in world.reviewer.open("late")
    assert "Asked." in world.reviewer.press("late-ask", loan["id"], reason="No answer")
    write_off = WriteOff.objects.get().pk
    approve = ("late-approve", loan["id"], write_off)
    assert "Another person must approve" in world.reviewer.press(*approve, amount="75925.71")
    assert "Written off" in world.finance.press(*approve, amount="75925.71")
    assert total(lenders, "lost") == D("75925.71")
    everything_is_right(world)
    # Her next payment still reaches the lenders.
    maya.post(f"loans/{loan['id']}/pay/", {"number": 4})
    from money.services import work

    work()
    assert total(lenders, "lost") < D("75925.71")
    everything_is_right(world)


@story("DEMO-B07", "DEMO-L02")
def test_nirmala_and_laxmi_wait_for_staff(world):
    """Staff approve less than Nirmala asked for. Laxmi first explains where her money is from."""
    nirmala, laxmi, *others = world.join_all(["DEMO-B07", "DEMO-L02", *NORMAL])
    asked = nirmala.borrow().json()
    assert asked["status"] == expected("DEMO-B07") == "IN_REVIEW"
    said = world.reviewer.press(
        "request-approve", "borrow", asked["id"], amount="200000", reason="Start smaller"
    )
    assert "Approved" in said

    plan = laxmi.lend().json()
    assert plan["status"] == ROWS["DEMO-L02"]["expected"]["status"] == "IN_REVIEW"
    about = ("lend", plan["id"])
    world.reviewer.press("request-ask", *about, text="Where does the money come from?")
    answer = {"text": "I sold a piece of land."}
    assert laxmi.post(f"lend-requests/{plan['id']}/answer/", answer).status_code == 200
    world.reviewer.press("request-approve", *about, amount="400000", reason="Papers are fine")
    assert laxmi.get(f"lend-requests/{plan['id']}/").json()["status"] == "OPEN"

    for lender in others:
        lender.lend()
    world.fund(nirmala, [laxmi, *others])
    loan = pay_month_by_month(world, nirmala, 24)
    assert total([laxmi, *others], "received") == D(loan["paid"])
    everything_is_right(world)


@story("DEMO-L03", "DEMO-L05")
def test_nabin_and_kamal_may_not_lend(world):
    nabin, kamal = world.join_all(["DEMO-L03", "DEMO-L05"])
    asked = nabin.lend().json()
    assert asked["status"] == ROWS["DEMO-L03"]["expected"]["status"] == "IN_REVIEW"
    said = world.reviewer.press("request-decline", "lend", asked["id"], reason="Shared phone")
    assert said
    assert nabin.get(f"lend-requests/{asked['id']}/").json()["status"] == "DECLINED"
    assert kamal.lend().json()["status"] == ROWS["DEMO-L05"]["expected"]["status"] == "DECLINED"
    assert not LendRequest.objects.filter(status="OPEN").exists()


@story("DEMO-L04")
def test_saritas_transfer_fails_and_everyone_gets_their_money_back(world):
    maya, sarita, *others = world.join_all(["DEMO-B06", "DEMO-L04", *NORMAL[:3]])
    maya.borrow()
    lenders = [*others, sarita]
    for lender in lenders:
        assert lender.lend().json()["status"] == "OPEN"
        pledge_what_fits(lender, None)
    from agreements.models import Agreement
    from agreements.tests.conftest import sign
    from money.services import balance, work

    agreement = Agreement.objects.get()
    for signer in [maya, *lenders]:
        assert sign(signer, agreement).status_code == 200
    (request,) = maya.get("borrow-requests/").json()["results"]
    add_account(maya)
    maya.post(f"borrow-requests/{request['id']}/pay-fee/")
    work()
    for lender in others:
        send(lender)
    assert balance() == 75000
    send(sarita)  # she has only NPR 10,000
    assert maya.get(f"borrow-requests/{request['id']}/").json()["status"] == "REFUNDED"
    assert not Loan.objects.exists()
    for lender in others:
        assert lender.get("pledges/").json()["results"][0]["payment"]["status"] == "REFUNDED"
    everything_is_right(world)


def test_no_story_is_missing():
    told = {code for codes in STORIES.values() for code in codes}
    assert told == set(ROWS)
