from datetime import date, timedelta
from decimal import Decimal
from io import StringIO

import pytest
from django.core.exceptions import ObjectDoesNotExist
from django.core.management import call_command
from django.db import transaction
from django.utils import timezone

from core.exceptions import DomainError
from core.models import AuditLog
from core.services import switch_scenario, update_settings
from integrations import services
from integrations.mifos.interface import (
    ESCROW_DEPOSIT,
    ESCROW_WITHDRAWAL,
    LENDERS_ESCROW,
    PRODUCT_TERMS,
)
from integrations.mifos.mock import MockMifos
from integrations.models import MockMifosRecord, OutboxItem

pytestmark = pytest.mark.django_db


def move(reference, amount="100.00", kind=ESCROW_DEPOSIT, account=LENDERS_ESCROW):
    return services.queue_escrow_move(
        kind, account=account, amount=Decimal(amount), on=date(2026, 12, 23), reference=reference
    )


def balance():
    return MockMifos().balance(LENDERS_ESCROW)


@pytest.fixture
def ready():
    services.setup_mifos()


def test_a_change_arrives_once(ready):
    item = move("move-1")
    assert balance() == 0
    assert [sent.pk for sent in services.send_outbox()] == [item.pk]
    assert services.send_outbox() == []
    item.refresh_from_db()
    assert (item.status, item.attempts, item.payload["amount"]) == ("sent", 1, "100.00")
    assert balance() == 100


def test_same_key_is_saved_once(ready):
    assert move("move-1").pk == move("move-1").pk
    with pytest.raises(DomainError) as error:
        move("move-1", "200.00")
    assert error.value.code == "outbox_key_reused"
    services.send_outbox()
    assert balance() == 100


def test_nothing_is_queued_when_our_change_fails():
    with pytest.raises(RuntimeError), transaction.atomic():
        move("move-1")
        raise RuntimeError
    assert not OutboxItem.objects.exists()


def test_waits_while_mifos_is_down_then_arrives_once(ready, fail, pause_is_over):
    fail("mifos", "no_reply")
    item, other = move("move-1"), move("move-2")
    assert len(services.send_outbox()) == 1  # no point in trying the second one
    item.refresh_from_db()
    assert (item.status, item.attempts) == ("waiting", 1)
    assert "not reply" in item.last_error
    assert services.send_outbox() == []  # the pause is not over
    fail("mifos", "")
    pause_is_over()
    assert [sent.pk for sent in services.send_outbox()] == [item.pk, other.pk]
    assert balance() == 200


def test_answer_got_lost_after_mifos_saved_it(ready, monkeypatch, pause_is_over):
    """The dangerous case: the money is in the books, but we never heard so."""
    real = MockMifos.apply

    def lost(self, *args, **kwargs):
        real(self, *args, **kwargs)
        raise services.MifosUnavailable("The line broke.")

    item = move("move-1")
    monkeypatch.setattr(MockMifos, "apply", lost)
    services.send_outbox()
    monkeypatch.setattr(MockMifos, "apply", real)
    pause_is_over()
    services.send_outbox()
    item.refresh_from_db()
    assert (item.status, item.attempts, item.round) == ("sent", 2, 1)
    assert balance() == 100


def test_pauses_grow_up_to_a_limit(ready, fail, pause_is_over):
    fail("mifos", "no_reply")
    item, pauses = move("move-1"), []
    for _ in range(9):
        pause_is_over()
        before = timezone.now()
        services.send_outbox()
        item.refresh_from_db()
        pauses.append(round((item.next_try_at - before).total_seconds()))
    assert pauses == [10, 20, 40, 80, 160, 320, 640, 900, 900]
    assert services._pause(100_000) == timedelta(minutes=15)


def test_a_refusal_stops_until_staff_try_again(ready, fail, admin_user):
    fail("mifos", "refused")
    item = move("move-1")
    services.send_outbox()
    fail("mifos", "")
    item.refresh_from_db()
    assert item.status == "refused"
    assert services.send_outbox() == []

    services.retry(item.pk, actor=admin_user)
    services.send_outbox()
    item.refresh_from_db()
    # Mifos repeats its "no" for the old key, so the second round has a new one.
    assert (item.status, item.round) == ("sent", 2)
    assert balance() == 100
    entry = AuditLog.objects.first()
    assert (entry.action, entry.actor) == ("outbox.retried", "admin")
    assert (entry.old_value, entry.new_value) == ("refused", "waiting")
    with pytest.raises(DomainError):
        services.retry(item.pk, actor=admin_user)


def test_a_group_keeps_its_order(ready, fail):
    """A withdrawal never overtakes the deposit before it. Other accounts carry on."""
    fail("mifos", "refused")
    deposit = move("move-1")
    services.send_outbox()
    fail("mifos", "")
    withdrawal = move("move-2", kind=ESCROW_WITHDRAWAL)
    other = move("move-3", account="borrowers-escrow")
    assert [sent.pk for sent in services.send_outbox()] == [other.pk]
    services.retry(deposit.pk, actor=None)
    assert [sent.pk for sent in services.send_outbox()] == [deposit.pk, withdrawal.pk]
    assert balance() == 0


def test_wrong_moves_are_not_queued():
    for amount in ("0", "-5", "1.005"):
        with pytest.raises(DomainError):
            move("move-1", amount)
    with pytest.raises(ValueError, match="Unknown escrow move"):
        move("move-1", account="my-own-pocket")
    with pytest.raises(ValueError, match="Unknown outbox action"):
        services.enqueue("loan.delete", {}, key="x")


def test_settings_change_reaches_the_loan_product(ready):
    update_settings({("", "min_pledge"): "2000"}, actor=None)
    assert not OutboxItem.objects.exists()  # Mifos does not use this one
    switch_scenario("CAP_LIFTED", actor=None)
    update_settings({("", "max_term_months"): "24"}, actor=None)
    assert len(services.send_outbox()) == 2
    product = MockMifosRecord.objects.get(kind="loan_product")
    assert (product.data["max_rate_pct"], product.data["max_term_months"]) == ("15.00", 24)
    assert {item.action for item in OutboxItem.objects.all()} == {PRODUCT_TERMS}


def test_overview_notices_that_nothing_is_sending(ready):
    move("move-1")
    assert not services.outbox_overview()["sender_silent"]
    OutboxItem.objects.update(next_try_at=timezone.now() - timedelta(minutes=2))
    assert services.outbox_overview()["sender_silent"]


def test_command_sends_and_says_what_happened(ready):
    item = move("move-1")
    out = StringIO()
    call_command("send_outbox", stdout=out)
    assert out.getvalue().strip() == f"Sent: item {item.pk} escrow.deposit"


@pytest.mark.django_db(transaction=True)
def test_two_senders_never_take_the_same_item():
    """While one sender holds an item, another sees nothing to do."""
    from concurrent.futures import ThreadPoolExecutor

    from django.db import connection

    services.setup_mifos()
    move("move-1")

    def second_sender():
        try:
            return services.send_outbox()
        finally:
            connection.close()

    with transaction.atomic():
        assert services._due(timezone.now()).select_for_update(skip_locked=True).first()
        with ThreadPoolExecutor(1) as pool:
            assert pool.submit(second_sender).result(timeout=10) == []
    assert len(services.send_outbox()) == 1


def test_the_watching_program_survives_a_reset(db, monkeypatch, capsys):
    """A record can vanish while it works on it. It stopped then, and nobody noticed."""
    from integrations.management.commands import send_outbox as command

    rounds, slept = [], []

    def work():
        rounds.append(1)
        if len(rounds) == 1:
            raise ObjectDoesNotExist("BorrowRequest matching query does not exist.")

    def sleep(seconds):
        slept.append(seconds)
        if len(rounds) == 2 or len(slept) > 5:
            raise KeyboardInterrupt

    # The test needs its connection until the end.
    monkeypatch.setattr(command, "close_old_connections", lambda: None)
    monkeypatch.setattr(command.recovery, "daily_work", work)
    monkeypatch.setattr(command.time, "sleep", sleep)
    call_command("send_outbox", watch=True)
    assert len(rounds) == 2
    assert "looking again" in capsys.readouterr().err
