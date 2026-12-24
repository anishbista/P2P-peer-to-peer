"""Step 11: repayment and sharing it out."""

from datetime import timedelta
from decimal import Decimal
from threading import Barrier, Thread

import pytest
from django.db import DatabaseError, connection, transaction
from django.db.models import Sum

from core.clock import add_months, today
from core.models import DemoClock
from demo import services as demo_tools
from integrations import services as integrations
from integrations.mifos.interface import BORROWERS_ESCROW, LENDERS_ESCROW
from integrations.models import MockPayment, OutboxItem
from loans import services as loans
from loans.models import Loan
from los import services as los
from los.tests.conftest import App
from money import services
from money.models import BankMessage, LenderPart, MoneyMove, Repayment
from notify.models import Notification

from .conftest import LENDERS, my_loan, pay_next, send_to_mifos, the_loan

D = Decimal
EIGHT = LENDERS[:1] + LENDERS[2:9]


def code(response):
    return response.status_code, response.json()["code"]


def messages(sender):
    return list(Notification.objects.filter(user=sender.user).values_list("code", flat=True))


def to_day(day):
    DemoClock.objects.update_or_create(pk=1, defaults={"date": day})


def to_due_day(borrower):
    to_day(services.next_payment(Loan.objects.get(borrower=borrower.user)).instalment.due_date)


def in_mifos(account=BORROWERS_ESCROW):
    return integrations.escrow_balance_in_mifos(account)


def portfolio(sender):
    return sender.get("lender/portfolio/").json()


# --- "Done when" ---


def test_one_instalment_of_eight_equal_lenders_adds_up(running):
    sita, lenders = running("DEMO-B01", EIGHT)
    to_due_day(sita)
    assert pay_next(sita).status_code == 200
    paid = MoneyMove.objects.filter(kind="PAYBACK", status="DONE")
    amounts = sorted(paid.values_list("amount", flat=True))
    assert sum(amounts) == D("17583.18")
    assert amounts == [D("2197.89")] * 2 + [D("2197.90")] * 6
    parts = LenderPart.objects.aggregate(principal=Sum("principal"), interest=Sum("interest"))
    assert parts == {"principal": D("15916.51"), "interest": D("1666.67")}
    # Escrow is empty again, here and in Mifos, and the loan knows of the payment.
    assert services.balance(BORROWERS_ESCROW) == 0
    send_to_mifos()
    assert in_mifos() == 0
    assert not OutboxItem.objects.exclude(status="sent").exists()
    assert messages(sita)[0] == "loan_payment_arrived"
    assert messages(lenders[0])[0] == "lent_paid"


def test_sitas_loan_is_closed_after_twelve_months(running):
    sita, lenders = running("DEMO-B01", EIGHT)
    for _ in range(12):
        assert the_loan(sita)["status"] == "ACTIVE"
        demo_tools.move_clock(months=1, actor=None)
    loan = the_loan(sita)
    assert (loan["status"], loan["next"], loan["left"]) == ("CLOSED", None, "0.00")
    assert loan["closed_on"] == str(today())
    assert loan["paid"] == "210998.15"
    assert [line["state"] for line in loan["instalments"]] == ["PAID"] * 12
    found = integrations.loan_in_mifos(loan["id"])
    assert found.is_closed
    assert not found.is_active
    assert in_mifos() == in_mifos(LENDERS_ESCROW) == 0

    # Lender totals equal what Sita paid.
    totals = [portfolio(sender)["totals"] for sender in lenders]
    assert sum(D(mine["received"]) for mine in totals) == D("210998.15")
    assert sum(D(mine["interest"]) for mine in totals) == D("10998.15")
    for mine in totals:
        assert D(mine["received"]) - D(mine["interest"]) == 25000
        assert (mine["to_come"], mine["late"], mine["lost"]) == ("0.00", "0.00", "0.00")
    received = [D(mine["received"]) for mine in totals]
    assert max(received) - min(received) <= D("0.01")
    assert messages(sita)[0] == "loan_closed"
    assert "lent_closed" in messages(lenders[0])
    # The bank paid out what came in.
    bank = MockPayment.objects.filter(service="bank", succeeded=True)
    out = bank.filter(payer=BORROWERS_ESCROW).aggregate(total=Sum("amount"))["total"]
    assert out == bank.filter(payee=BORROWERS_ESCROW).aggregate(total=Sum("amount"))["total"]


def test_maya_stops_after_three(running):
    maya, lenders = running()
    for _ in range(5):
        demo_tools.move_clock(months=1, actor=None)
    loan = the_loan(maya)
    states = [line["state"] for line in loan["instalments"]]
    # The fifth is due today, so it is not late yet.
    assert states == ["PAID"] * 3 + ["LATE"] + ["OPEN"] * 8
    assert loan["next"]["number"] == 4
    assert loan["next"]["is_late"] is True
    assert loan["next"]["can_pay"] is True
    mine = portfolio(lenders[0])["totals"]
    assert D(mine["late"]) > 0
    # A payment that comes late is the oldest one, and is shared out as usual.
    assert pay_next(maya).status_code == 200
    assert the_loan(maya)["next"]["number"] == 5


# --- Paying ---


def test_what_the_borrower_sees_and_when_they_can_pay(running):
    maya, _ = running()
    loan = the_loan(maya)
    start = today()
    assert loan["next"] == {
        "number": 1,
        "due_date": str(add_months(start, 1)),
        "amount": "8791.59",
        "opens_on": str(start),
        "can_pay": True,
        "is_late": False,
    }
    assert (loan["paid"], loan["left"]) == ("0.00", "105499.05")
    assert loan["id"] == my_loan(maya)["id"]
    # One instalment ahead is fine. The next one opens after the first was due.
    assert pay_next(maya).status_code == 200
    loan = the_loan(maya)
    assert loan["next"]["number"] == 2
    assert loan["next"]["can_pay"] is False
    assert loan["next"]["opens_on"] == str(add_months(start, 1) + timedelta(days=1))
    assert loan["payments"][0]["number"] == 1
    assert loan["paid"] == "8791.59"
    assert code(pay_next(maya)) == (409, "payment_not_due")
    to_day(add_months(start, 1) + timedelta(days=1))
    assert the_loan(maya)["next"]["can_pay"] is True


def test_an_instalment_is_paid_once(running):
    maya, lenders = running()
    path = f"loans/{the_loan(maya)['id']}/pay/"
    first, second = (maya.post(path, {"number": 1}, key="k" * 32) for _ in range(2))
    assert first.json() == second.json()
    assert first.json()["under_way"] == "8791.59"
    assert first.json()["instalments"][0]["state"] == "UNDER_WAY"
    assert code(maya.post(path, {"number": 1})) == (409, "payment_not_due")
    services.work()
    assert code(maya.post(path, {"number": 1})) == (409, "payment_not_due")
    assert Repayment.objects.count() == 1
    assert lenders[0].post(path, {"number": 2}).status_code == 404  # not hers
    assert maya.post(path, {}).status_code == 400


def test_a_repeated_bank_message_changes_nothing(running, fail):
    maya, _ = running()
    fail("bank", "twice")
    pay_next(maya)
    before = MoneyMove.objects.count(), LenderPart.objects.count(), OutboxItem.objects.count()
    MockPayment.objects.filter(service="bank").update(copies=2)
    services.daily_work()
    after = MoneyMove.objects.count(), LenderPart.objects.count(), OutboxItem.objects.count()
    assert before == after
    assert BankMessage.objects.filter(outcome="REPEATED").exists()
    assert services.balance(BORROWERS_ESCROW) == 0


def test_a_payment_that_fails_can_be_tried_again(running, fail):
    maya, lenders = running()
    fail("bank", "failed")
    pay_next(maya)
    loan = the_loan(maya)
    assert (loan["failed_before"], loan["next"]["number"], loan["paid"]) == (True, 1, "0.00")
    assert messages(maya)[0] == "loan_payment_failed"
    assert not LenderPart.objects.exists()
    assert portfolio(lenders[0])["totals"]["received"] == "0.00"
    fail("bank", "")
    pay_next(maya)
    loan = the_loan(maya)
    assert (loan["failed_before"], loan["next"]["number"]) == (False, 2)


def test_a_lender_who_could_not_be_paid(running, fail):
    maya, lenders = running()
    maya.post(f"loans/{the_loan(maya)['id']}/pay/", {"number": 1})
    services._hand_over()  # her money leaves her bank
    fail("bank", "failed")
    services.work()
    assert services.balance(BORROWERS_ESCROW) == D("8791.59")
    mine = portfolio(lenders[0])
    assert mine["totals"]["received"] == "0.00"
    assert mine["loans"][0]["received"][0]["has_arrived"] is False
    assert [stay.account for stay in services.in_escrow()] == [BORROWERS_ESCROW]
    to_day(today() + timedelta(days=2))
    services.daily_work()
    assert services.in_escrow()[0].is_overdue
    fail("bank", "")
    failed = services.undelivered()
    assert len(failed) == 4
    for move in failed:
        services.try_again(move.pk, actor=None)
    services.work()
    assert services.undelivered() == services.in_escrow() == []
    assert services.balance(BORROWERS_ESCROW) == 0
    assert sum(D(portfolio(s)["totals"]["received"]) for s in lenders) == D("8791.59")
    send_to_mifos()
    assert in_mifos() == 0


def test_mifos_is_down_while_money_moves(running, fail):
    maya, lenders = running()
    fail("mifos", "no_reply")
    pay_next(maya)
    send_to_mifos()
    assert the_loan(maya)["paid"] == "8791.59"
    assert D(portfolio(lenders[0])["totals"]["received"]) > 0
    fail("mifos", "")
    send_to_mifos()
    assert in_mifos() == 0
    assert not OutboxItem.objects.exclude(status="sent").exists()


# --- Paying everything back early ---


def test_paying_everything_back_early(running):
    sita, lenders = running("DEMO-B01", EIGHT)
    to_due_day(sita)
    pay_next(sita)
    send_to_mifos()
    to_day(today() + timedelta(days=13))
    path = f"loans/{the_loan(sita)['id']}/payoff/"
    offer = sita.get(path).json()
    assert offer["principal"] == "184083.49"
    assert 0 < D(offer["interest"]) < 700
    assert code(sita.post(path, {"amount": "184083.49"})) == (409, "amount_changed")
    assert sita.post(path, {"amount": offer["amount"]}).json()["under_way"] == offer["amount"]
    services.work()
    loan = the_loan(sita)
    assert loan["status"] == "CLOSED"
    assert [line["state"] for line in loan["instalments"]] == ["PAID"] + ["NOT_NEEDED"] * 11
    assert D(loan["paid"]) == D("17583.18") + D(offer["amount"])
    assert loan["payments"][0]["number"] is None
    send_to_mifos()
    assert integrations.loan_in_mifos(loan["id"]).is_closed
    assert in_mifos() == 0
    totals = [portfolio(sender)["totals"] for sender in lenders]
    assert {D(mine["received"]) - D(mine["interest"]) for mine in totals} == {D(25000)}
    assert sum(D(mine["received"]) for mine in totals) == D(loan["paid"])
    assert code(sita.get(path)) == (409, "payment_not_due")


def test_the_bank_is_slow_with_an_early_payoff(running, fail):
    """The amount is of the day she pressed "Pay", and so is the date in Mifos."""
    maya, _ = running()
    to_day(today() + timedelta(days=10))
    path = f"loans/{the_loan(maya)['id']}/payoff/"
    fail("bank", "late")
    maya.post(path, {"amount": maya.get(path).json()["amount"]})
    services.work()
    assert the_loan(maya)["status"] == "ACTIVE"
    fail("bank", "")
    demo_tools.move_clock(actor=None)
    assert the_loan(maya)["status"] == "CLOSED"
    send_to_mifos()
    assert integrations.loan_in_mifos(the_loan(maya)["id"]).is_closed


def test_when_paying_off_has_to_wait(running, fail):
    maya, _ = running()
    due = services.next_payment(Loan.objects.get()).instalment.due_date
    path = f"loans/{the_loan(maya)['id']}/payoff/"
    pay_next(maya)  # before its day
    loan = the_loan(maya)
    assert (loan["can_pay_off"], loan["pays_off_from"]) == (False, str(due))
    assert code(maya.get(path)) == (409, "payoff_not_yet")
    to_day(due)
    assert the_loan(maya)["can_pay_off"] is True
    assert code(maya.get(path)) == (409, "books_not_ready")  # not sent to Mifos yet
    send_to_mifos()
    assert maya.get(path).json()["interest"] == "0.00"
    fail("mifos", "no_reply")
    assert code(maya.get(path)) == (503, "mifos_unavailable")


# --- Reminders ---


def test_reminders_before_and_on_the_day_once_each(running):
    maya, _ = running()
    due = services.next_payment(Loan.objects.get()).instalment.due_date
    for days, soon, now in [(4, 0, 0), (3, 1, 0), (2, 1, 0), (0, 1, 1)]:
        to_day(due - timedelta(days=days))
        services.daily_work()
        services.daily_work()
        found = messages(maya)
        assert (found.count("loan_due_soon"), found.count("loan_due_today")) == (soon, now), days
    message = Notification.objects.filter(user=maya.user).first()
    assert message.data == {"amount": "8,791.59", "until": str(due)}
    pay_next(maya)
    services.daily_work()
    assert messages(maya).count("loan_due_today") == 1


def test_no_reminder_after_paying_early(running):
    maya, _ = running()
    due = services.next_payment(Loan.objects.get()).instalment.due_date
    pay_next(maya)
    to_day(due)
    services.daily_work()
    assert "loan_due_today" not in messages(maya)


# --- What lenders see ---


def test_portfolio(running):
    maya, lenders = running()
    prakash = lenders[0]
    before = portfolio(prakash)
    assert before["totals"]["lent"] == "25000.00"
    assert before["totals"]["to_come"] == before["loans"][0]["totals"]["to_come"]
    everyone = [portfolio(sender)["totals"] for sender in lenders]
    assert sum(D(mine["to_come"]) for mine in everyone) == D("105499.05")
    pay_next(maya)
    after = portfolio(prakash)
    got = after["loans"][0]["received"][0]
    assert D(got["amount"]) == D(got["principal"]) + D(got["interest"])
    # What was expected is exactly what came.
    assert got["amount"] == before["loans"][0]["next_amount"]
    both = D(after["totals"]["received"]) + D(after["totals"]["to_come"])
    assert both == D(before["totals"]["to_come"])
    one = prakash.get(f"lender/portfolio/{after['loans'][0]['pledge']}/")
    assert one.json() == after["loans"][0]
    text = str(one.json())
    assert "Maya" in text
    assert "Demo" not in text  # never the last name
    assert lenders[1].get(f"lender/portfolio/{after['loans'][0]['pledge']}/").status_code == 404
    assert portfolio(maya) == {"totals": dict.fromkeys(before["totals"], "0.00"), "loans": []}


def test_repaid_money_frees_the_limits(running):
    maya, lenders = running()
    prakash = lenders[0]
    pay_next(maya)
    repaid = Repayment.objects.get().principal
    assert loans.owed_by(maya.user) == 100000 - repaid
    part = LenderPart.objects.get(share__lender=prakash.user).principal
    assert los.lent_by(prakash.user) == 25000 - part
    send_to_mifos()
    to_day(Loan.objects.get().instalments.get(number=1).due_date)
    path = f"loans/{the_loan(maya)['id']}/payoff/"
    maya.post(path, {"amount": maya.get(path).json()["amount"]})
    services.work()
    assert loans.owed_by(maya.user) == loans.monthly_of(maya.user) == 0
    assert los.lent_by(prakash.user) == 0
    assert loans.repaid_count(maya.user) == 1


# --- Records ---


def test_repayments_cannot_be_changed_or_deleted(running):
    maya, _ = running()
    pay_next(maya)
    for action in (
        lambda: Repayment.objects.update(interest=0),
        lambda: LenderPart.objects.update(principal=0),
        lambda: Repayment.objects.all()._raw_delete("default"),
        lambda: LenderPart.objects.all()._raw_delete("default"),
        lambda: MoneyMove.objects.filter(kind="PAYBACK").update(part=None),
    ):
        with pytest.raises(DatabaseError), transaction.atomic():
            action()


@pytest.mark.parametrize("delivered", [True, False])
def test_reset_demo_clears_repayments_too(running, fail, delivered):
    maya, _ = running()
    maya.post(f"loans/{the_loan(maya)['id']}/pay/", {"number": 1})
    services._hand_over()
    fail("bank", "" if delivered else "failed")
    services.work()
    send_to_mifos()
    assert in_mifos() == (0 if delivered else D("8791.59"))
    demo_tools.reset_demo(actor=None)
    for model in (Repayment, LenderPart, MoneyMove, Loan):
        assert not model.objects.exists()
    send_to_mifos()
    assert in_mifos() == services.balance(BORROWERS_ESCROW) == 0


@pytest.mark.django_db(transaction=True)
def test_two_phones_pay_at_the_same_moment(running):
    maya, _ = running(amount="25000", lenders=LENDERS[:1])
    path = f"loans/{the_loan(maya)['id']}/pay/"
    start, answers = Barrier(2), []

    def press():
        mine = App(maya.user, "DEMO-B06")
        start.wait()
        try:
            answers.append(mine.post(path, {"number": 1}).status_code)
        finally:
            connection.close()

    threads = [Thread(target=press) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    services.work()
    assert sorted(answers) == [200, 409]
    assert Repayment.objects.count() == 1
    assert services.balance(BORROWERS_ESCROW) == 0
