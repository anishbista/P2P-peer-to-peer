"""Step 10: funding and payout."""

from datetime import timedelta
from decimal import Decimal
from threading import Barrier, Thread

import pytest
from django.db import DatabaseError, connection, transaction

from core.clock import today
from core.models import AuditLog
from core.services import switch_scenario, update_settings
from demo import services as demo_tools
from integrations import services as integrations
from integrations.mifos.interface import LENDERS_ESCROW
from integrations.models import MockPayment, OutboxItem
from integrations.outside.interface import PaymentMessage, Service
from loans import services as loans
from loans.models import Instalment, Loan
from los import services as los
from los.models import BorrowRequest, LendRequest
from los.tests.conftest import App
from market.models import Pledge
from money import services
from money.models import BankMessage, LenderShare, MoneyMove
from notify.models import Notification

from .conftest import LENDERS, my_loan, my_pledge, pay_fee, send, send_to_mifos

SARITA = "DEMO-L04"


def code(response):
    return response.status_code, response.json()["code"]


def messages(sender):
    return list(Notification.objects.filter(user=sender.user).values_list("code", flat=True))


def statuses(kind):
    return sorted(MoneyMove.objects.filter(kind=kind).values_list("status", flat=True))


def in_mifos():
    return integrations.escrow_balance_in_mifos(LENDERS_ESCROW)


# --- "Done when" ---


def test_sitas_loan_from_the_last_signature_to_the_payout(signed):
    sita, lenders = signed("DEMO-B01", LENDERS[:1] + LENDERS[2:9])
    assert my_loan(sita)["fee_payment"]["status"] == "DUE"
    assert my_pledge(lenders[0])["payment"] is None  # the fee comes first
    assert pay_fee(sita).status_code == 200
    assert my_loan(sita)["fee_payment"]["status"] == "DONE"
    for sender in lenders[:7]:
        assert send(sender).status_code == 200
    assert services.balance() == 175000
    assert my_loan(sita)["status"] == "FUNDING"
    send(lenders[7])

    assert my_loan(sita)["status"] == "PAID_OUT"
    assert services.balance() == 0
    send_to_mifos()
    assert in_mifos() == 0
    loan = Loan.objects.get()
    assert str(loan.pk) == my_loan(sita)["id"]
    found = integrations.loan_in_mifos(str(loan.pk))
    assert found.is_active

    services.daily_work()
    copy = list(loan.instalments.all())
    assert [(i.number, i.amount) for i in copy][:1] == [(1, Decimal("17583.18"))]
    assert len(copy) == 12
    assert sum(item.principal for item in copy) == 200000
    assert [i.due_date for i in copy] == [i.due_date for i in found.schedule.instalments]
    assert sum(share.amount for share in loan.shares.all()) == 200000
    assert messages(sita)[0] == "borrow_paid"
    assert messages(lenders[0])[0] == "pledge_lent"
    assert my_pledge(lenders[0])["status"] == "LENT"


def test_a_repeated_bank_message_changes_nothing(paid, fail):
    maya, lenders = paid()
    fail("bank", "twice")
    for sender in lenders:
        send(sender)
    assert my_loan(maya)["status"] == "PAID_OUT"
    assert services.balance() == 0
    used = BankMessage.objects.filter(service="bank", outcome="USED").count()
    assert used == 6  # with the fee, which came before
    assert BankMessage.objects.filter(outcome="REPEATED").count() == 5
    # Days later once more, and after everything has ended.
    before = MoneyMove.objects.count(), OutboxItem.objects.count(), Loan.objects.count()
    MockPayment.objects.filter(service="bank").update(copies=3)
    services.daily_work()
    assert before == (MoneyMove.objects.count(), OutboxItem.objects.count(), Loan.objects.count())
    send_to_mifos()
    assert in_mifos() == 0


def test_saritas_transfer_fails_and_everyone_is_refunded(paid):
    maya, lenders = paid(lenders=[LENDERS[0], SARITA, LENDERS[2], LENDERS[3]])
    prakash, sarita, hari, gita = lenders
    send(prakash)
    send(hari)
    assert services.balance() == 50000
    send(sarita)  # she has 10,000 in the bank

    assert my_loan(maya)["status"] == "REFUNDED"
    assert statuses("SHARE") == ["DONE", "DONE", "DROPPED", "FAILED"]
    assert statuses("REFUND") == ["DONE", "DONE"]
    assert statuses("FEE_REFUND") == ["DONE"]
    assert services.balance() == 0
    send_to_mifos()
    assert in_mifos() == 0
    assert not Loan.objects.exists()
    assert [my_pledge(s)["payment"]["status"] for s in lenders] == [
        "REFUNDED",
        "FAILED",
        "REFUNDED",
        "DROPPED",
    ]
    assert messages(prakash)[:2] == ["pledge_refunded", "pledge_refund"]
    assert messages(sarita)[0] == "pledge_failed"
    assert messages(gita)[0] == "pledge_returned"
    assert messages(maya)[0] == "borrow_refunded"
    # Everyone has their own money again, also the borrower's fee.
    bank = MockPayment.objects.filter(service="bank", succeeded=True)
    for sender in (prakash, hari):
        who = integrations.bank_account(sender.user)
        assert bank.get(payer=who).amount == bank.get(payee=who).amount == 25000
    assert LendRequest.objects.filter(status="OPEN").count() == 4


def test_mifos_stops_in_the_middle_of_a_payout(paid, fail):
    maya, lenders = paid()
    for sender in lenders[:2]:
        send(sender)
    send_to_mifos()
    assert in_mifos() == 50000
    fail("mifos", "no_reply")
    for sender in lenders[2:]:
        send(sender)
    # The bank has paid her, so for people it is done. The books wait.
    assert my_loan(maya)["status"] == "PAID_OUT"
    send_to_mifos()
    services.daily_work()
    assert not Instalment.objects.exists()
    assert OutboxItem.objects.filter(status="waiting", group=LENDERS_ESCROW).count() == 3

    fail("mifos", "")
    send_to_mifos()
    services.daily_work()
    assert in_mifos() == 0
    assert integrations.loan_in_mifos(str(Loan.objects.get().pk)).is_active
    assert Instalment.objects.count() == 12
    assert not OutboxItem.objects.exclude(status="sent").exists()


# --- The fee ---


def test_a_cancelled_fee_can_be_paid_again(signed, fail):
    maya, lenders = signed()
    fail("bank", "failed")
    pay_fee(maya)
    payment = my_loan(maya)["fee_payment"]
    assert (payment["status"], payment["failed_before"], payment["can_pay"]) == ("DUE", True, True)
    assert my_pledge(lenders[0])["payment"] is None
    fail("bank", "")
    pay_fee(maya)
    assert my_loan(maya)["fee_payment"]["status"] == "DONE"
    assert statuses("FEE") == ["DONE", "FAILED"]
    assert my_pledge(lenders[0])["payment"]["can_pay"] is True


def test_without_a_fee_the_lenders_are_asked_at_once(signed):
    update_settings({("", "platform_fee_pct"): "0"}, actor=None)
    maya, lenders = signed()
    assert my_loan(maya)["fee_payment"] is None
    assert my_pledge(lenders[0])["payment"]["status"] == "DUE"


def test_the_fee_never_touches_escrow(paid):
    paid()
    assert services.balance() == 0
    assert not OutboxItem.objects.filter(group=LENDERS_ESCROW).exists()


# --- Who may send, and when ---


def test_a_share_is_sent_once(paid):
    maya, lenders = paid()
    path = f"pledges/{my_pledge(lenders[0])['id']}/pay/"
    first, second = (lenders[0].post(path, key="k" * 32) for _ in range(2))
    assert first.json() == second.json()
    assert first.json()["payment"]["status"] == "ASKED"
    assert code(lenders[0].post(path)) == (409, "payment_not_due")
    services.work()
    assert my_pledge(lenders[0])["payment"]["status"] == "DONE"
    assert statuses("SHARE") == ["DONE", "DUE", "DUE", "DUE"]
    assert lenders[1].post(path).status_code == 404  # not hers
    assert maya.post(f"borrow-requests/{my_loan(maya)['id']}/pay-fee/").status_code == 409


def test_before_everyone_has_signed_nobody_can_pay(listed, lender, app):
    from .conftest import pledge

    listing = listed("DEMO-B06", amount="25000")
    prakash = lender()
    pledge(prakash, listing)
    assert code(prakash.post(f"pledges/{my_pledge(prakash)['id']}/pay/")) == (
        409,
        "payment_not_due",
    )
    maya = app("DEMO-B06")
    path = f"borrow-requests/{my_loan(maya)['id']}/pay-fee/"
    assert code(maya.post(path)) == (409, "payment_not_due")
    assert not MoneyMove.objects.exists()


def test_the_bank_does_not_answer(paid, fail):
    _, lenders = paid()
    fail("bank", "no_reply")
    send(lenders[0])
    assert my_pledge(lenders[0])["payment"]["status"] == "ASKED"
    assert MockPayment.objects.count() == 1  # only the fee
    fail("bank", "")
    services.work()
    assert my_pledge(lenders[0])["payment"]["status"] == "DONE"


# --- Time ---


def test_nobody_pays_the_fee(signed):
    maya, lenders = signed()
    assert my_loan(maya)["fee_payment"]["pay_until"] == str(today() + timedelta(days=2))
    for day in range(1, 3):
        demo_tools.move_clock(actor=None)
        assert messages(maya).count("borrow_fee") == day + 1
    demo_tools.move_clock(actor=None)
    assert my_loan(maya)["status"] == "REFUNDED"
    assert statuses("FEE") == ["DROPPED"]
    assert messages(lenders[0])[0] == "pledge_returned"


def test_after_the_first_share_the_others_have_one_day(paid):
    maya, lenders = paid()
    assert my_pledge(lenders[1])["payment"]["pay_until"] == str(today() + timedelta(days=2))
    send(lenders[0])
    tomorrow = today() + timedelta(days=1)
    assert my_pledge(lenders[1])["payment"]["pay_until"] == str(tomorrow)
    demo_tools.move_clock(actor=None)
    send(lenders[1])
    assert my_loan(maya)["status"] == "FUNDING"
    demo_tools.move_clock(actor=None)
    assert my_loan(maya)["status"] == "REFUNDED"
    assert services.balance() == 0
    assert statuses("SHARE") == ["DONE", "DONE", "DROPPED", "DROPPED"]


def test_a_late_message_after_the_end_goes_back_too(paid, fail):
    maya, lenders = paid()
    send(lenders[0])
    demo_tools.move_clock(actor=None)
    fail("bank", "late")
    send(lenders[1])  # the message comes tomorrow, when the time is over for the others
    fail("bank", "")
    MockPayment.objects.filter(copies=1).update(message_on=today() + timedelta(days=5))
    demo_tools.move_clock(actor=None)
    assert my_loan(maya)["status"] == "REFUNDED"
    assert my_pledge(lenders[1])["payment"]["status"] == "REFUNDING"
    for _ in range(4):
        demo_tools.move_clock(actor=None)
    assert my_pledge(lenders[1])["payment"]["status"] == "REFUNDED"
    assert services.balance() == 0


def test_money_that_stays_too_long_gives_one_warning_a_day(paid, fail):
    _, lenders = paid()
    for sender in lenders[:3]:
        send(sender)
    MoneyMove.objects.filter(status="DUE").update(pay_until=today() + timedelta(days=9))
    demo_tools.move_clock(actor=None)
    services.daily_work()
    warnings = AuditLog.objects.filter(action="escrow.overdue")
    assert not warnings.exists()  # one day is allowed
    demo_tools.move_clock(actor=None)
    services.daily_work()
    assert warnings.count() == 1
    assert [stay.is_overdue for stay in services.in_escrow()] == [True]
    demo_tools.move_clock(actor=None)
    assert warnings.count() == 2
    assert "NPR 75,000" in warnings.first().note


# --- What else can go wrong ---


def test_the_payout_fails(paid, fail):
    maya, lenders = paid()
    for sender in lenders[:3]:
        send(sender)
    lenders[3].post(f"pledges/{my_pledge(lenders[3])['id']}/pay/")
    services._hand_over()  # his money leaves his bank
    fail("bank", "failed")
    services.work()
    assert my_loan(maya)["status"] == "REFUNDED"
    assert statuses("PAYOUT") == ["FAILED"]
    assert not Loan.objects.exists()
    # The refunds failed as well. Finance try again when the bank works.
    assert statuses("REFUND") == ["FAILED"] * 4
    assert services.balance() == 100000
    fail("bank", "")
    failed = services.undelivered()
    assert len(failed) == 5  # with the fee
    for move in failed:
        services.try_again(move.pk, actor=None)
    services.work()
    assert services.balance() == 0
    assert services.undelivered() == []
    with pytest.raises(Exception, match="does not need a new try"):
        services.try_again(failed[0].pk, actor=None)
    send_to_mifos()
    assert in_mifos() == 0


@pytest.mark.parametrize("why", ["blocked", "rate"])
def test_no_payout_when_the_loan_is_not_allowed_any_more(paid, why):
    if why == "rate":
        switch_scenario("CAP_LIFTED", actor=None)
        borrower, lenders = paid("DEMO-B02", LENDERS[:1], amount="25000")  # 13%
        switch_scenario("LEGAL_CAP", actor=None)
    else:
        borrower, lenders = paid(amount="25000", lenders=LENDERS[:1])
        borrower.user.is_active = False
        borrower.user.save()
    send(lenders[0])
    assert BorrowRequest.objects.get().status == "REFUNDED"
    assert statuses("REFUND") == ["DONE"]
    assert services.balance() == 0


def test_messages_that_do_not_fit_are_kept_and_do_nothing(paid, monkeypatch):
    _, lenders = paid()
    lenders[0].post(f"pledges/{my_pledge(lenders[0])['id']}/pay/")
    move = MoneyMove.objects.get(status="ASKED")
    strange = [
        PaymentMessage("not-ours", True, Decimal(5)),
        PaymentMessage(str(LendRequest.objects.first().pk), True, Decimal(5)),
        PaymentMessage(str(move.pk), True, Decimal("24999.99")),
    ]
    for message in strange:
        with transaction.atomic():
            services._receive(Service.BANK, message)
    assert sorted(BankMessage.objects.filter(service="bank").values_list("outcome", flat=True)) == [
        "UNKNOWN",
        "UNKNOWN",
        "USED",  # the fee
        "WRONG_AMOUNT",
    ]
    move.refresh_from_db()
    assert move.status == "ASKED"
    assert services.balance() == 0


def test_a_payout_cannot_be_stopped(paid, fail):
    _, lenders = paid(amount="25000", lenders=LENDERS[:1])
    lenders[0].post(f"pledges/{my_pledge(lenders[0])['id']}/pay/")
    services._hand_over()
    services._read_messages(Service.BANK)
    assert statuses("PAYOUT") == ["ASKED"]
    with pytest.raises(Exception, match="cannot be stopped"):
        los.move(BorrowRequest.objects.get(), "REFUNDED")
    services.work()
    assert Loan.objects.exists()


@pytest.mark.django_db(transaction=True)
def test_the_last_two_shares_arrive_at_the_same_moment(paid):
    maya, lenders = paid(amount="50000", lenders=LENDERS[:1] + LENDERS[2:3])
    paths = [f"pledges/{my_pledge(sender)['id']}/pay/" for sender in lenders]
    start, answers = Barrier(2), []

    def press(sender, path, name):
        mine = App(sender.user, name)
        start.wait()
        try:
            answers.append(mine.post(path).status_code)
            services.work()
        finally:
            connection.close()

    names = ["DEMO-L01", "DEMO-L06"]
    threads = [Thread(target=press, args=args) for args in zip(lenders, paths, names, strict=True)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    services.work()
    assert answers == [200, 200]
    assert my_loan(maya)["status"] == "PAID_OUT"
    assert statuses("PAYOUT") == ["DONE"]
    assert services.balance() == 0


# --- Limits after the payout ---


def test_lent_and_owed_money_counts_towards_the_limits(paid, listed):
    maya, lenders = paid()
    prakash = lenders[0]
    for sender in lenders:
        send(sender)
    # 100,000 offered, of which 25,000 is lent now: together still 100,000.
    assert prakash.get("lend-requests/limits/").json()["max_amount"] == "900000.00"
    assert prakash.get("lend-requests/").json()["results"][0]["left"] == "75000.00"
    assert los.lent_by(prakash.user) == 25000
    # She owes 100,000 of the 500,000 she may owe, and pays 8,791.59 a month.
    assert maya.get("borrow-requests/limits/").json()["max_amount"] == "400000.00"
    assert loans.monthly_of(maya.user) == Decimal("8791.59")
    second = listed("DEMO-B06", amount="20000")
    facts = second.request.decision.facts
    assert facts["platform.outstanding"] == "100000.00"
    assert facts["platform.open_instalments"] == "8791.59"
    # He has already lent her the most he may.
    offer = prakash.get(f"listings/{second.pk}/").json()["offer"]
    assert offer["problem"]["code"] == "borrower_cap"


def test_a_cancelled_lend_request_does_not_free_lent_money(paid):
    _, lenders = paid()
    for sender in lenders:
        send(sender)
    prakash = lenders[0]
    mine = prakash.get("lend-requests/").json()["results"][0]
    prakash.post(f"lend-requests/{mine['id']}/cancel/")
    assert prakash.get("lend-requests/limits/").json()["max_amount"] == "975000.00"


# --- Records ---


def test_money_records_cannot_be_changed_or_deleted(paid):
    _, lenders = paid()
    for sender in lenders:
        send(sender)
    send_to_mifos()
    services.daily_work()
    done = MoneyMove.objects.filter(status="DONE")
    for action in (
        lambda: done.update(status="DUE"),
        lambda: done.update(amount=1),
        lambda: BankMessage.objects.update(succeeded=False),
        lambda: LenderShare.objects.update(amount=1),
        lambda: Loan.objects.update(amount=1),
        lambda: Instalment.objects.update(interest=0),
        lambda: LenderShare.objects.all().delete(),
        lambda: BankMessage.objects.all().delete(),
        lambda: Instalment.objects.all().delete(),
        lambda: MoneyMove.objects.all()._raw_delete("default"),
        lambda: Loan.objects.all()._raw_delete("default"),
    ):
        with pytest.raises(DatabaseError), transaction.atomic():
            action()


@pytest.mark.parametrize("shares_sent", [2, 4])
def test_reset_demo_empties_the_escrow_in_mifos(paid, shares_sent):
    _, lenders = paid()
    for sender in lenders[:shares_sent]:
        send(sender)
    send_to_mifos()
    assert in_mifos() == (50000 if shares_sent == 2 else 0)
    demo_tools.reset_demo(actor=None)
    for model in (MoneyMove, BankMessage, LenderShare, Loan, Pledge, BorrowRequest):
        assert not model.objects.exists()
    send_to_mifos()
    assert in_mifos() == services.balance() == 0
