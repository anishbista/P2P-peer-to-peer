"""Step 12: late loans, default and loss."""

from datetime import timedelta
from decimal import Decimal
from threading import Barrier, Thread

import pytest
from django.db import DatabaseError, connection, transaction
from django.db.models import Sum

from cde import services as cde
from core.clock import add_months, today
from core.exceptions import Conflict, DomainError, NotAllowed
from core.models import AuditLog, DemoClock, PlatformSetting
from demo import services as demo_tools
from integrations import services as integrations
from integrations.mifos.interface import BORROWERS_ESCROW
from integrations.models import OutboxItem
from loans import services as loans
from loans.models import Loan
from los import services as los
from money import services as money
from money.models import LenderPart
from money.tests.conftest import LENDERS, pay_next, send_to_mifos, the_loan
from notify.models import Notification
from notify.services import text_of
from recovery import services
from recovery.models import LossRecord, WriteOff

from .conftest import months

D = Decimal
LOSS = D("75925.71")


def told(sender, code):
    return Notification.objects.filter(user=sender.user, code=code).order_by("pk")


def to_day(day):
    DemoClock.objects.update_or_create(pk=1, defaults={"date": day})


def totals(sender):
    return sender.get("lender/portfolio/").json()["totals"]


def status_of(loan):
    loan.refresh_from_db()
    return loan.status


# --- "Done when" ---


def test_maya_becomes_late_and_then_defaulted(running):
    maya, _ = running()
    seen = []
    for _ in range(7):
        months(1)
        loan = Loan.objects.get(borrower=maya.user)
        seen.append((loan.status, loans.days_late(loan)))
    assert [status for status, _ in seen] == ["ACTIVE"] * 4 + ["LATE"] * 2 + ["DEFAULTED"]
    assert seen[3][1] == 0  # the fourth instalment is due today
    assert seen[5][1] <= 90 < seen[6][1]
    assert the_loan(maya)["status"] == "DEFAULTED"


def test_the_loss_after_a_write_off(defaulted, staff):
    maya, lenders, loan = defaulted()
    asked = services.ask_write_off(loan, reason="No answer since April", actor=staff())
    assert asked.amount == LOSS
    assert status_of(loan) == "DEFAULTED"  # one person changes nothing
    assert totals(lenders[0])["lost"] == "0.00"
    services.approve_write_off(asked.pk, amount=LOSS, actor=staff("Finance"))
    assert status_of(loan) == "WRITTEN_OFF"

    lost = [D(totals(sender)["lost"]) for sender in lenders]
    assert len(lost) == 4
    assert sum(lost) == LOSS
    assert all(abs(one - D("18981.43")) <= D("0.01") for one in lost)
    assert sorted(LossRecord.objects.values_list("amount", flat=True)) == sorted(lost)
    mine = totals(lenders[0])
    assert (mine["to_come"], mine["late"]) == ("0.00", "0.00")
    # Lent = got back + lost.
    assert D(mine["received"]) - D(mine["interest"]) + D(mine["lost"]) == D(mine["lent"])

    send_to_mifos()
    found = integrations.loan_in_mifos(str(loan.pk))
    assert found.is_written_off
    assert not found.is_active
    assert not found.is_closed
    assert not OutboxItem.objects.exclude(status="sent").exists()
    assert text_of(told(lenders[0], "lent_written_off").get()).startswith(
        "The loan you lent NPR 25,000 for was written off. You have lost NPR 18,981.4"
    )
    assert "You still owe it" in text_of(told(maya, "loan_written_off").get())


def test_one_person_alone_cannot_write_off(defaulted, staff, admin_user):
    _, _, loan = defaulted()
    for person in (staff(), staff("Admin"), admin_user):
        asked = services.ask_write_off(loan, reason="Gone", actor=person)
        with pytest.raises(NotAllowed) as error:
            services.approve_write_off(asked.pk, amount=LOSS, actor=person)
        assert error.value.code == "own_write_off"
        assert status_of(loan) == "DEFAULTED"
        services.reject_write_off(asked.pk, reason="Taking it back", actor=person)
    assert not LossRecord.objects.exists()
    # The database refuses it too, whatever the code does.
    one = staff()
    with pytest.raises(DatabaseError), transaction.atomic():
        WriteOff.objects.create(
            loan=loan,
            status="APPROVED",
            reason="x",
            amount=1,
            days_late=91,
            asked_by=one,
            asked_on=today(),
            decided_by=one,
        )


# --- Late days ---


def test_the_exact_days(running):
    maya, _ = running()
    loan = Loan.objects.get(borrower=maya.user)
    due = loan.instalments.get(number=1).due_date
    for days, status in [(0, "ACTIVE"), (1, "LATE"), (90, "LATE"), (91, "DEFAULTED")]:
        to_day(due + timedelta(days=days))
        services.daily_work()
        assert (loans.days_late(loan), status_of(loan)) == (days, status)
    services.daily_work()
    moved = AuditLog.objects.filter(action="loan.status", target=str(loan)).order_by("pk")
    assert list(moved.values_list("new_value", flat=True)) == ["ACTIVE", "LATE", "DEFAULTED"]


def test_a_long_jump_passes_late_on_the_way(running):
    maya, lenders = running()
    to_day(today() + timedelta(days=200))
    services.daily_work()
    assert status_of(Loan.objects.get(borrower=maya.user)) == "DEFAULTED"
    assert told(lenders[0], "lent_late").count() == told(lenders[0], "lent_defaulted").count() == 1


def test_the_setting_decides_when(running):
    PlatformSetting.objects.filter(key="default_after_days_late").update(value=40)
    maya, _ = running()
    loan = Loan.objects.get(borrower=maya.user)
    to_day(loan.instalments.get(number=1).due_date + timedelta(days=41))
    services.daily_work()
    assert status_of(loan) == "DEFAULTED"


def test_catching_up(running):
    maya, lenders = running()
    loan = Loan.objects.get(borrower=maya.user)
    to_day(loan.instalments.get(number=2).due_date + timedelta(days=5))
    services.daily_work()
    assert pay_next(maya).status_code == 200
    assert status_of(loan) == "LATE"  # the second one is late too
    assert not told(maya, "loan_caught_up").exists()
    assert pay_next(maya).status_code == 200
    assert status_of(loan) == "ACTIVE"  # at once, not only the next day
    assert told(maya, "loan_caught_up").count() == told(lenders[0], "lent_caught_up").count() == 1


def test_a_defaulted_loan_stays_so_until_it_is_paid(defaulted):
    maya, lenders, loan = defaulted()
    while loans.days_late(loan):
        assert pay_next(maya).status_code == 200
    services.daily_work()
    assert status_of(loan) == "DEFAULTED"
    send_to_mifos()
    payoff = maya.get(f"loans/{loan.pk}/payoff/").json()
    assert maya.post(f"loans/{loan.pk}/payoff/", {"amount": payoff["amount"]}).status_code == 200
    money.work()
    assert status_of(loan) == "CLOSED"
    assert totals(lenders[0])["lost"] == "0.00"


def test_a_slow_bank_makes_nobody_late(running, fail):
    maya, _ = running()
    loan = Loan.objects.get(borrower=maya.user)
    due = loan.instalments.get(number=1).due_date
    to_day(due)
    fail("bank", "no_reply")
    assert maya.post(f"loans/{loan.pk}/pay/", {"number": 1}).status_code == 200
    to_day(due + timedelta(days=3))
    services.daily_work()
    assert status_of(loan) == "ACTIVE"
    # The transfer fails after all: now it is late.
    fail("bank", "failed")
    money.work()
    services.daily_work()
    assert status_of(loan) == "LATE"


def test_a_slow_early_payoff_makes_nobody_late(running, fail):
    maya, _ = running()
    loan = Loan.objects.get(borrower=maya.user)
    amount = maya.get(f"loans/{loan.pk}/payoff/").json()["amount"]
    fail("bank", "no_reply")
    assert maya.post(f"loans/{loan.pk}/payoff/", {"amount": amount}).status_code == 200
    to_day(loan.instalments.get(number=1).due_date + timedelta(days=2))
    services.daily_work()
    assert status_of(loan) == "ACTIVE"


def test_people_who_pay_on_time_are_never_late(running):
    sita, lenders = running("DEMO-B01", LENDERS[:1] + LENDERS[2:9])
    demo_tools.move_clock(actor=None)  # so a month later is a day after the due date
    months(3)
    loan = Loan.objects.get(borrower=sita.user)
    assert money.unpaid_instalments(loan)[0].number == 4
    assert status_of(loan) == "ACTIVE"
    assert not told(sita, "loan_late").exists()
    assert not told(lenders[0], "lent_late").exists()


# --- Messages ---


def test_reminders_are_polite_and_not_too_often(running):
    maya, lenders = running()
    loan = Loan.objects.get(borrower=maya.user)
    due = loan.instalments.get(number=1).due_date
    others = Notification.objects.exclude(user=maya.user).exclude(
        user__in=[sender.user for sender in lenders]
    )
    before = others.count()
    days = []
    for late in range(1, 23):
        to_day(due + timedelta(days=late))
        for _ in range(2):  # the job runs every few seconds
            services.daily_work()
        if told(maya, "loan_late").filter(sent_on=today()).exists():
            days.append(late)
    assert days == [1, 8, 15, 22]
    assert told(maya, "loan_late").count() == 4
    message = told(maya, "loan_late").first()
    assert message.data == {"amount": "8,791.59", "until": str(due)}
    # Lenders hear once that it is late, and nobody else hears anything.
    assert told(lenders[0], "lent_late").count() == 1
    assert "You can lose money" in text_of(told(lenders[0], "lent_late").get())
    assert others.count() == before


def test_the_reminder_names_everything_that_is_late(running):
    maya, _ = running()
    loan = Loan.objects.get(borrower=maya.user)
    to_day(loan.instalments.get(number=2).due_date + timedelta(days=1))
    services.daily_work()
    assert told(maya, "loan_late").get().data["amount"] == "17,583.18"


def test_one_message_on_the_day_of_default(defaulted):
    maya, _, _ = defaulted()
    assert told(maya, "loan_defaulted").get().sent_on == today()
    assert not told(maya, "loan_late").filter(sent_on=today()).exists()
    for days, count in ((6, 0), (1, 1)):  # a week later the reminders go on
        to_day(today() + timedelta(days=days))
        services.daily_work()
        assert told(maya, "loan_late").filter(sent_on=today()).count() == count


def test_no_reminder_after_a_write_off(written_off):
    maya, _, _ = written_off()
    count = told(maya, "loan_late").count()
    to_day(today() + timedelta(days=30))
    services.daily_work()
    assert told(maya, "loan_late").count() == count


def test_lenders_hear_how_much_is_at_risk(defaulted):
    _, lenders, _ = defaulted()
    message = told(lenders[0], "lent_defaulted").get()
    assert message.data["days"] == "90"
    assert abs(D(message.data["left"].replace(",", "")) - D("18981.43")) <= D("0.01")
    assert "you may lose it" in text_of(message)


def test_no_reminder_while_a_payment_is_under_way(running, fail):
    maya, _ = running()
    loan = Loan.objects.get(borrower=maya.user)
    to_day(loan.instalments.get(number=1).due_date + timedelta(days=1))
    fail("bank", "no_reply")
    pay_next(maya)
    services.daily_work()
    assert status_of(loan) == "LATE"  # asked for a day too late
    assert not told(maya, "loan_late").exists()


# --- Limits and credit decisions ---


def test_a_late_borrower_cannot_borrow_again(running):
    maya, lenders = running()
    loan = Loan.objects.get(borrower=maya.user)
    assert cde._platform_facts(maya.user)["platform.days_late_now"] == 0
    assert cde._platform_facts(lenders[0].user)["platform.days_late_now"] is None
    to_day(loan.instalments.get(number=1).due_date + timedelta(days=1))
    services.daily_work()
    assert cde._platform_facts(maya.user)["platform.days_late_now"] == 1
    body = {"amount": "10000", "term_months": 3, "purpose": "Books", "consent": True}
    asked = maya.post("borrow-requests/", body).json()
    assert asked["status"] == "DECLINED"
    assert "R11" in [reason["code"] for reason in asked["reasons"]]


def test_a_written_off_loan_still_counts_for_the_borrower(written_off):
    maya, lenders, loan = written_off()
    assert loans.owed_by(maya.user) == LOSS
    assert loans.monthly_of(maya.user) == loan.monthly_amount
    assert loans.days_late_of(maya.user) > 90
    assert los.lent_by(lenders[0].user) == 0  # that money is gone, so it fills no limit


# --- Writing off ---


def test_only_a_defaulted_loan(running, staff):
    maya, _ = running()
    loan = Loan.objects.get(borrower=maya.user)
    for days in (0, 31):
        to_day(loan.instalments.get(number=1).due_date + timedelta(days=days))
        services.daily_work()
        with pytest.raises(Conflict) as error:
            services.ask_write_off(loan, reason="Gone", actor=staff())
        assert error.value.code == "not_defaulted"


def test_asking(defaulted, staff):
    maya, lenders, loan = defaulted()
    with pytest.raises(DomainError) as error:
        services.ask_write_off(loan, reason="  ", actor=staff())
    assert error.value.code == "reason_required"
    for own in (maya.user, lenders[0].user):
        with pytest.raises(NotAllowed) as error:
            services.ask_write_off(loan, reason="Gone", actor=own)
        assert error.value.code == "own_loan"
    services.ask_write_off(loan, reason="Gone", actor=staff())
    with pytest.raises(Conflict) as error:
        services.ask_write_off(loan, reason="Gone", actor=staff())
    assert error.value.code == "write_off_waiting"


def test_deciding(defaulted, staff):
    maya, lenders, loan = defaulted()
    first, second = staff(), staff()
    asked = services.ask_write_off(loan, reason="Gone", actor=first)
    with pytest.raises(NotAllowed):
        services.approve_write_off(asked.pk, amount=LOSS, actor=lenders[0].user)
    services.reject_write_off(asked.pk, reason="Call them first", actor=second)
    assert status_of(loan) == "DEFAULTED"
    with pytest.raises(Conflict) as error:
        services.approve_write_off(asked.pk, amount=LOSS, actor=second)
    assert error.value.code == "write_off_decided"
    # Asked again, and the borrower pays in between: the loss is another one now.
    asked = services.ask_write_off(loan, reason="Gone", actor=first)
    pay_next(maya)
    with pytest.raises(Conflict) as error:
        services.approve_write_off(asked.pk, amount=LOSS, actor=second)
    assert error.value.code == "amount_changed"
    left = money.principal_left(loan)
    done = services.approve_write_off(asked.pk, amount=left, actor=second)
    assert done.amount == left < LOSS
    assert sum(LossRecord.objects.values_list("amount", flat=True)) == left
    actions = AuditLog.objects.filter(action__startswith="write_off").order_by("pk")
    assert [line.action.split(".")[1] for line in actions] == [
        "asked",
        "rejected",
        "asked",
        "approved",
    ]


def test_not_while_the_borrower_is_paying(defaulted, staff, fail):
    maya, _, loan = defaulted()
    asked = services.ask_write_off(loan, reason="Gone", actor=staff())
    fail("bank", "no_reply")
    pay_next(maya)
    with pytest.raises(Conflict) as error:
        services.approve_write_off(asked.pk, amount=LOSS, actor=staff())
    assert error.value.code == "payment_under_way"


def test_nobody_approves_after_the_first_account_is_deleted(defaulted, staff):
    _, _, loan = defaulted()
    first = staff()
    asked = services.ask_write_off(loan, reason="Gone", actor=first)
    first.delete()
    with pytest.raises(NotAllowed):
        services.approve_write_off(asked.pk, amount=LOSS, actor=staff())
    services.reject_write_off(asked.pk, reason="Ask again", actor=staff())


# --- Money that comes later ---


def test_money_after_default_is_shared_out(defaulted):
    maya, _, _ = defaulted()
    assert pay_next(maya).status_code == 200
    parts = LenderPart.objects.filter(repayment__instalment__number=4)
    assert parts.count() == 4
    assert sum(part.amount for part in parts) == D("8791.59")
    send_to_mifos()
    assert not OutboxItem.objects.exclude(status="sent").exists()


def test_money_after_a_write_off_makes_the_loss_smaller(written_off):
    maya, lenders, loan = written_off()
    view = the_loan(maya)
    assert (view["status"], view["next"]["number"], view["next"]["can_pay"]) == (
        "WRITTEN_OFF",
        4,
        True,
    )
    assert (view["can_pay_off"], view["pays_off_from"]) == (False, None)
    assert maya.get(f"loans/{loan.pk}/payoff/").json()["code"] == "payment_not_due"
    before = totals(lenders[0])
    assert pay_next(maya).status_code == 200
    fourth = loan.instalments.get(number=4)
    assert sum(D(totals(sender)["lost"]) for sender in lenders) == LOSS - fourth.principal
    after = totals(lenders[0])
    assert abs(D(after["received"]) - D(before["received"]) - D("2197.90")) <= D("0.01")
    assert after["to_come"] == "0.00"
    assert told(lenders[0], "lent_recovered").count() == 1
    # What was recorded as lost that day stays as it was.
    assert LossRecord.objects.aggregate(total=Sum("amount"))["total"] == LOSS
    send_to_mifos()
    assert OutboxItem.objects.filter(action="loan.recover", status="sent").count() == 1
    assert integrations.escrow_balance_in_mifos(BORROWERS_ESCROW) == 0


def test_everything_is_paid_after_a_write_off(written_off):
    maya, lenders, loan = written_off()
    to_day(add_months(loan.paid_out_on, 12))
    for _ in range(9):
        assert pay_next(maya).status_code == 200
    view = the_loan(maya)
    assert (view["status"], view["next"], view["left"]) == ("WRITTEN_OFF", None, "0.00")
    assert told(maya, "loan_closed").count() == 1
    for sender in lenders:
        mine = totals(sender)
        assert (mine["lost"], mine["to_come"]) == ("0.00", "0.00")
        assert D(mine["received"]) - D(mine["interest"]) == 25000
    assert loans.owed_by(maya.user) == 0
    assert loans.days_late_of(maya.user) == 0
    send_to_mifos()
    assert not OutboxItem.objects.exclude(status="sent").exists()
    assert integrations.loan_in_mifos(str(loan.pk)).is_written_off
    assert loans.repaid_count(maya.user) == 0


# --- Records ---


def test_write_offs_cannot_be_changed_or_deleted(written_off):
    written_off()
    asked, loss = WriteOff.objects.get(), LossRecord.objects.first()
    for change in (
        lambda: WriteOff.objects.update(amount=1),
        lambda: WriteOff.objects.update(status="REJECTED"),
        lambda: WriteOff.objects.update(asked_by=asked.decided_by),
        lambda: WriteOff.objects.update(reason="x"),
        lambda: LossRecord.objects.update(amount=1),
        lambda: loss.delete(),
        lambda: WriteOff.objects.all()._raw_delete("default"),
    ):
        with pytest.raises(DatabaseError), transaction.atomic():
            change()
    asked.asked_by.delete()  # the account of a staff member can still go
    asked.refresh_from_db()
    assert asked.asked_by is None
    assert asked.amount == LOSS


def test_reset_demo(written_off):
    maya, _, _ = written_off()
    pay_next(maya)
    demo_tools.reset_demo(actor=None)
    for model in (WriteOff, LossRecord, Loan):
        assert not model.objects.exists()
    send_to_mifos()
    assert not OutboxItem.objects.exclude(status="sent").exists()


@pytest.mark.django_db(transaction=True)
def test_two_people_approve_at_the_same_moment(defaulted, staff):
    _, _, loan = defaulted()
    asked = services.ask_write_off(loan, reason="Gone", actor=staff())
    start, answers = Barrier(2), []

    def approve(person):
        start.wait()
        try:
            services.approve_write_off(asked.pk, amount=LOSS, actor=person)
            answers.append("done")
        except Conflict as error:
            answers.append(error.code)
        finally:
            connection.close()

    threads = [Thread(target=approve, args=[person]) for person in (staff(), staff("Finance"))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(answers) == ["done", "write_off_decided"]
    assert LossRecord.objects.count() == 4
    assert OutboxItem.objects.filter(action="loan.write_off").count() == 1
