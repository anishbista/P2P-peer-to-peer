"""Step 13: the daily check."""

from dataclasses import replace
from datetime import timedelta
from decimal import Decimal

import pytest
from django.db import DatabaseError, transaction
from django.utils import timezone

from core.clock import add_months, today
from core.models import AuditLog, DemoClock
from demo import services as demo_tools
from integrations.models import MockMifosRecord, OutboxItem
from loans.models import Loan
from money import services as money
from money.models import LenderPart, LenderShare, MoneyMove, Repayment
from money.tests.conftest import pay_next, send_to_mifos
from recovery.models import LossRecord
from reports import checks, services
from reports.models import DailyCheck

D = Decimal


def found(level="PROBLEM"):
    """The texts of a new check."""
    check = services.run_check()
    return [finding["text"] for finding in check.findings if finding["level"] == level]


@pytest.fixture
def paid_once(running):
    maya, _ = running()
    pay_next(maya)
    send_to_mifos()
    return maya


# --- "Done when": a wrong number is caught ---


def test_everything_is_equal(paid_once):
    check = services.run_check()
    assert (check.result, check.loans, check.findings) == ("GOOD", 1, [])


def test_a_wrong_share(paid_once, wrong_number):
    share = LenderShare.objects.first()
    wrong_number(share, amount=share.amount + 1)
    texts = found()
    assert "the shares add up to NPR 100,001, not 100,000" in texts[0]
    assert any(
        "lenders still own NPR 92,042.74, but it should be NPR 92,041.74" in t for t in texts
    )
    assert services.last_check().loans == 0


def test_a_wrong_part_of_a_lender(paid_once, wrong_number):
    part = LenderPart.objects.first()
    wrong_number(part, principal=part.principal - D("0.01"))
    assert any("was not divided exactly" in text for text in found())


def test_money_of_one_lender_given_to_another(paid_once, wrong_number):
    first, second = LenderPart.objects.order_by("pk")[:2]
    wrong_number(first, principal=first.principal - 5)
    wrong_number(second, principal=second.principal + 5)
    (text,) = found()  # every total is still right
    assert f"User {first.share.lender_id} did not get exactly their part" in text
    assert f"User {second.share.lender_id} did not get exactly their part" in text


def test_a_wrong_repayment(paid_once, wrong_number):
    wrong_number(Repayment.objects.get(), principal=D("7000"))
    assert any("was not divided exactly" in text for text in found())


def test_a_wrong_transfer(paid_once, wrong_number):
    move = MoneyMove.objects.filter(kind="PAYBACK").first()
    wrong_number(move, amount=move.amount - 100)
    texts = found()
    assert "Borrowers' escrow: NPR 100 by our records, but NPR 0 in Mifos" in texts
    assert "Borrowers' escrow: it holds NPR 100, but NPR 0 is on its way to someone" in texts


def test_a_wrong_number_in_mifos(paid_once):
    loan = MockMifosRecord.objects.get(kind="loan")
    loan.data["paid"] = 2
    loan.save()
    (text,) = found()
    assert "lenders still own NPR 92,041.74, but it should be NPR 84,017.16" in text
    assert "interest paid NPR 833.33, but it should be NPR 1,600.34" in text


def test_a_payment_in_mifos_that_only_paid_interest(paid_once, monkeypatch):
    """Found with the real Mifos: a small wrong payment there leaves the loan money as it was."""
    ask = checks.integrations.loan_in_mifos

    def wrong(reference):
        answer = ask(reference)
        return replace(answer, interest_paid=answer.interest_paid + 100)

    monkeypatch.setattr(checks.integrations, "loan_in_mifos", wrong)
    (text,) = found()
    assert "interest paid NPR 833.33, but it should be NPR 933.33" in text


def test_loans_that_ended(running):
    """Paid back early after one instalment: closed, with less interest than planned."""
    maya, _ = running()
    pay_next(maya)
    send_to_mifos()
    DemoClock.objects.create(date=add_months(today(), 1) + timedelta(days=9))
    loan = Loan.objects.get()
    amount = maya.get(f"loans/{loan.pk}/payoff/").json()["amount"]
    assert maya.post(f"loans/{loan.pk}/payoff/", {"amount": amount}).status_code == 200
    money.work()
    send_to_mifos()
    loan.refresh_from_db()
    assert loan.status == "CLOSED"
    assert services.run_check().result == "GOOD"


def test_a_loan_that_mifos_does_not_have(paid_once):
    MockMifosRecord.objects.filter(kind="loan").delete()
    assert "Mifos does not have it" in found()[0]


def test_a_wrong_loss(written_off, wrong_number):
    maya, _, _ = written_off()
    assert services.run_check().result == "GOOD"
    pay_next(maya)
    send_to_mifos()
    assert services.run_check().findings == []  # also with money that came later
    loss = LossRecord.objects.first()
    wrong_number(loss, amount=loss.amount + 1)
    assert "lenders lost NPR 75,926.71, but it should be NPR 75,925.71" in found()[0]


def test_money_that_stays_in_escrow(running, fail):
    maya, _ = running()
    maya.post(f"loans/{Loan.objects.get().pk}/pay/", {"number": 1})
    money._hand_over()
    fail("bank", "failed")  # the lenders cannot be paid
    money.work()
    send_to_mifos()
    assert services.run_check().result == "GOOD"  # it may stay for a day
    DemoClock.objects.create(date=today() + timedelta(days=2))
    (text,) = found()
    assert "NPR 8,791.59 of Borrow request" in text
    assert "is in escrow since" in text


# --- What could not be compared is not "good" ---


def test_mifos_does_not_answer(paid_once, fail, wrong_number):
    fail("mifos", "no_reply")
    check = services.run_check()
    assert (check.result, check.loans) == ("UNKNOWN", 0)
    assert [f["area"] for f in check.findings] == ["Loans", "Escrow", "Escrow"]
    # Our own records are still looked at.
    share = LenderShare.objects.first()
    wrong_number(share, amount=share.amount + 1)
    check = services.run_check()
    assert check.result == "PROBLEM"
    assert check.findings[0]["level"] == "PROBLEM"  # problems first


def test_a_change_on_its_way(running):
    maya, _ = running()
    pay_next(maya)  # not sent to Mifos yet
    check = services.run_check()
    assert check.result == "UNKNOWN"
    assert "a change is still on its way to Mifos" in check.findings[0]["text"]
    send_to_mifos()
    assert services.run_check().result == "GOOD"


def test_stuck_changes(paid_once):
    item = OutboxItem.objects.first()
    OutboxItem.objects.filter(pk=item.pk).update(status="waiting")
    assert not [text for text in found() if "Outbox item" in text]
    OutboxItem.objects.filter(pk=item.pk).update(created_at=timezone.now() - timedelta(minutes=61))
    assert f"Outbox item {item.pk} " in found()[0]
    assert "waits for over 60 min" in found()[0]
    OutboxItem.objects.filter(pk=item.pk).update(status="refused")
    assert "Mifos refused it" in found()[0]


def test_a_payment_while_the_check_looks(running, monkeypatch):
    """The loan is read, then a payment arrives, then Mifos answers. The second look is right."""
    maya, _ = running()
    ask, looks = checks.integrations.loan_in_mifos, []

    def slow(reference):
        answer = ask(reference)
        if not looks:
            pay_next(maya)
            send_to_mifos()
        looks.append(reference)
        return answer

    monkeypatch.setattr(checks.integrations, "loan_in_mifos", slow)
    assert services.run_check().result == "GOOD"
    assert len(looks) == 2


# --- Every day ---


def test_once_a_day_by_itself(paid_once, staff):
    services.daily_work()
    services.daily_work()
    assert DailyCheck.objects.count() == 1
    assert services.last_check().actor == "System"
    services.run_check(actor=staff("Finance"))  # by hand, as often as one likes
    services.daily_work()
    assert DailyCheck.objects.count() == 2
    assert AuditLog.objects.filter(action="check.done").count() == 2
    demo_tools.move_clock(actor=None)
    assert DailyCheck.objects.count() == 3
    assert services.last_check().checked_on == today()
    assert services.last_check().result == "GOOD"


def test_it_looks_again_when_mifos_was_silent(paid_once, fail, monkeypatch):
    fail("mifos", "no_reply")
    services.daily_work()
    services.daily_work()
    assert DailyCheck.objects.count() == 1  # not every few seconds
    fail("mifos", "")
    later = timezone.now() + timedelta(minutes=61)
    monkeypatch.setattr("reports.services.timezone.now", lambda: later)
    services.daily_work()
    assert services.last_check().result == "GOOD"


def test_nothing_to_check_without_loans(demo):
    services.daily_work()
    assert not DailyCheck.objects.exists()


def test_a_check_cannot_be_changed(paid_once):
    services.run_check()
    for change in (
        lambda: DailyCheck.objects.update(result="GOOD"),
        lambda: DailyCheck.objects.all()._raw_delete("default"),
    ):
        with pytest.raises(DatabaseError), transaction.atomic():
            change()
    demo_tools.reset_demo(actor=None)
    assert not DailyCheck.objects.exists()
