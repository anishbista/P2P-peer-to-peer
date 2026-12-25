"""Where the money of a person comes from and goes to."""

import pytest
from django.db import DatabaseError, transaction
from django.urls import reverse

from core.models import AuditLog
from core.services import update_settings
from demo import helpers
from demo import services as demo_tools
from integrations.models import Consent, MockPayment, ServiceCall
from los.models import BorrowRequest
from los.tests.conftest import app, demo, mock_mode, person  # noqa: F401  (shared fixtures)
from market.tests.conftest import lender, listed  # noqa: F401
from money import services as money
from money.models import MoneyMove
from money.tests.conftest import (  # noqa: F401
    add_account,
    my_loan,
    my_pledge,
    paid,
    pay_fee,
    pay_next,
    running,
    send,
    signed,
    the_loan,
)
from payment_accounts import services
from payment_accounts.models import PaymentAccount

SITA, MAYA = "DEMO-B01", "DEMO-B06"
NUMBER = "0123 4567-8900 4321"


def code(response):
    return response.status_code, response.json()["code"]


@pytest.fixture
def sita(app):  # noqa: F811
    return app(SITA)


def add(who, **changes):
    data = {"provider": "nabil", "number": NUMBER, "consent": True}
    return who.post("payment-account/", data | changes)


# --- Adding and changing ---


def test_an_account_in_the_name_of_the_id(sita):
    before = sita.get("payment-account/").json()
    assert (before["account"], before["holder"]) == (None, "Sita Demo")
    assert {"code": "nabil", "name": "Nabil Bank"} in before["banks"]
    added = add(sita)
    assert added.status_code == 200
    shown = {"kind": "BANK", "provider": "Nabil Bank", "ending": "4321", "holder": "Sita Demo"}
    assert added.json()["account"] == shown
    assert sita.get("payment-account/").json()["account"] == shown
    saved = PaymentAccount.objects.get()
    assert saved.number == "0123456789004321"  # without the spaces
    assert Consent.objects.filter(user=sita.user, service="bank").count() == 1
    assert ServiceCall.objects.get(user=sita.user).outcome == "answered"


def test_nobody_but_the_bank_sees_the_whole_number(sita, admin_client):
    answer = add(sita)
    assert "0123456789004321" not in answer.content.decode()
    assert "0123456789" not in str(list(AuditLog.objects.values()))
    account = PaymentAccount.objects.get()
    page = reverse("admin:payment_accounts_paymentaccount_change", args=[account.pk])
    assert b"0123456789004321" not in admin_client.get(page).content
    page = reverse("portal:user", args=[sita.user.registration.pk])
    shown = admin_client.get(page).content.decode()
    assert "Nabil Bank, ending 4321" in shown
    assert "0123456789004321" not in shown


@pytest.mark.parametrize(
    ("wrong", "field"),
    [
        ({"provider": "none"}, "provider"),
        ({"number": "1234567"}, "number"),
        ({"number": "1" * 21}, "number"),
        ({"number": "12345678AB"}, "number"),
        ({"number": "१२३४५६७८९०"}, "number"),
        ({"consent": False}, "consent"),
    ],
)
def test_what_is_refused(sita, wrong, field):
    response = add(sita, **wrong)
    assert (response.status_code, response.json()["field"]) == (400, field)
    assert not PaymentAccount.objects.exists()
    assert not ServiceCall.objects.filter(user=sita.user).exists()  # the bank was not even asked


def test_the_bank_says_no_or_nothing(sita, fail):
    fail("bank", "not_theirs")
    assert code(add(sita)) == (400, "account_not_yours")
    fail("bank", "no_reply")
    assert code(add(sita)) == (503, "provider_unavailable")
    assert not PaymentAccount.objects.exists()
    outcomes = (
        ServiceCall.objects.filter(user=sita.user).order_by("pk").values_list("outcome", flat=True)
    )
    assert list(outcomes) == ["answered", "no_reply"]


def test_an_account_belongs_to_one_person(sita, app):  # noqa: F811
    add(sita)
    assert code(add(app(MAYA))) == (400, "account_not_yours")
    assert add(app(MAYA), provider="global_ime").status_code == 200  # the same number elsewhere


def test_a_new_one_replaces_the_old_one(sita):
    add(sita)
    add(sita)  # the same again changes nothing
    assert PaymentAccount.objects.count() == 1
    add(sita, number="99998888777766")
    old, new = PaymentAccount.objects.order_by("pk")
    assert old.replaced_on
    assert services.account_of(sita.user) == new
    add(sita)  # and back again
    assert services.account_of(sita.user).ending == "4321"


def test_who_is_not_approved_cannot_add_one(sita):
    sita.user.registration.status = "submitted"
    sita.user.registration.save()
    assert code(add(sita)) == (403, "not_approved")


# --- Paying needs one ---


def test_the_fee_and_the_share_need_an_account(signed):  # noqa: F811
    maya, lenders = signed()
    path = f"borrow-requests/{my_loan(maya)['id']}/pay-fee/"
    assert code(maya.post(path)) == (409, "payment_account_needed")
    assert my_loan(maya)["fee_payment"]["can_pay"] is True  # nothing happened yet
    add_account(maya)
    assert maya.post(path).status_code == 200
    money.work()
    fee = MoneyMove.objects.get(kind="FEE")
    assert (fee.status, fee.account) == ("DONE", services.account_of(maya.user))
    assert MockPayment.objects.get(key=str(fee.pk)).service == "bank"

    share = f"pledges/{my_pledge(lenders[0])['id']}/pay/"
    assert code(lenders[0].post(share)) == (409, "payment_account_needed")
    add_account(lenders[0])
    assert lenders[0].post(share).status_code == 200


def test_every_transfer_knows_its_account(running):  # noqa: F811
    maya, _ = running()
    pay_next(maya)
    moves = MoneyMove.objects.all()
    assert {move.kind for move in moves} == {"FEE", "SHARE", "PAYOUT", "REPAYMENT", "PAYBACK"}
    assert all(move.account == services.account_of(move.person) for move in moves)


def test_the_account_of_a_transfer_never_changes(signed):  # noqa: F811
    maya, _ = signed()
    pay_fee(maya)
    with pytest.raises(DatabaseError), transaction.atomic():
        MoneyMove.objects.filter(kind="FEE").update(account=None)


def test_an_instalment_and_paying_early_need_an_account(running):  # noqa: F811
    """Someone whose loan began before there were payment accounts."""
    maya, _ = running()
    PaymentAccount.objects.filter(user=maya.user).update(replaced_on="2026-12-24")
    loan = the_loan(maya)
    path = f"loans/{loan['id']}/"
    assert code(maya.post(f"{path}pay/", {"number": 1})) == (409, "payment_account_needed")
    amount = maya.get(f"{path}payoff/").json()["amount"]
    refused = maya.post(f"{path}payoff/", {"amount": amount})
    assert code(refused) == (409, "payment_account_needed")
    assert not MoneyMove.objects.filter(kind="REPAYMENT").exists()


def test_a_refund_goes_back_to_where_the_money_came_from(signed, fail):  # noqa: F811
    maya, lenders = signed()
    pay_fee(maya)
    send(lenders[0])
    came_from = services.account_of(lenders[0].user)
    add(lenders[0], number="5555666677778888")
    assert services.account_of(lenders[0].user) != came_from
    fail("bank", "failed")
    send(lenders[1])
    fail("bank", "")
    for move in money.undelivered():
        money.try_again(move.pk, actor=None)
    money.work()
    refunds = MoneyMove.objects.filter(kind="REFUND", status="DONE")
    assert [refund.account for refund in refunds] == [came_from]


def test_no_change_while_a_transfer_is_under_way(signed, fail):  # noqa: F811
    maya, _ = signed()
    add_account(maya)
    fail("bank", "late")
    pay_fee(maya)
    assert code(add(maya, number="5555666677778888")) == (409, "account_in_use")
    fail("bank", "")
    MockPayment.objects.update(message_on="2026-12-24")
    money.work()
    assert add(maya, number="5555666677778888").status_code == 200


def test_without_a_fee_the_borrower_needs_one_to_sign(listed, lender, app):  # noqa: F811
    """The payout comes by itself, so this is the last moment to ask."""
    from agreements.models import Agreement
    from agreements.tests.conftest import ask_code, sign
    from market.tests.conftest import pledge

    update_settings({("", "platform_fee_pct"): "0"}, actor=None)
    listing = listed(MAYA, amount="25000")
    prakash, maya = lender(), app(MAYA)
    assert pledge(prakash, listing).status_code == 201
    agreement = Agreement.objects.get()
    assert code(ask_code(maya, agreement)) == (409, "payment_account_needed")
    assert sign(prakash, agreement).status_code == 200  # is asked when he sends
    add_account(maya)
    assert sign(maya, agreement).status_code == 200
    assert BorrowRequest.objects.get().status == "FUNDING"


# --- Demo ---


def test_demo_people_start_without_one(sita):
    add(sita)
    demo_tools.reset_demo(actor=None)
    assert not PaymentAccount.objects.exists()
    helpers.prepare_maya(actor=None)
    owners = {account.user.mock_person.code for account in PaymentAccount.objects.all()}
    assert MAYA in owners
    assert not owners & {SITA, "DEMO-L01"}
