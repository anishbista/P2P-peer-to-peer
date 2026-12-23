"""The mock services, and the rule that nobody is checked without a consent."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from core.exceptions import DomainError
from core.models import DemoClock
from integrations import services
from integrations.models import Consent, MockPerson, ServiceCall
from integrations.outside.interface import (
    PaymentMessage,
    Service,
    ServiceUnavailable,
)
from integrations.outside.mocks import MockBank

CHECKS = {
    Service.BUREAU: services.check_bureau,
    Service.INCOME: services.check_income,
    Service.BANK: services.check_bank_account,
}


def check(service, user):
    return CHECKS[service](user, consent=services.give_consent(user, service, "To test"))


@pytest.mark.parametrize("service", CHECKS)
def test_same_person_same_answer(user, django_user_model, service):
    first = check(service, user)
    assert check(service, user) == first
    others = {
        check(service, django_user_model.objects.create_user(f"+97798000000{n:02d}"))
        for n in range(10)
    }
    assert len(others | {first}) > 1  # not simply the same for everybody


def test_each_check_needs_its_own_consent(user, django_user_model):
    consent = services.give_consent(user, Service.INCOME, "To see the income")
    with pytest.raises(DomainError) as error:
        services.check_bureau(user, consent=consent)
    assert error.value.code == "consent_required"
    other = django_user_model.objects.create_user("+9779800000001")
    with pytest.raises(DomainError):
        services.check_income(other, consent=consent)
    assert not ServiceCall.objects.exists()
    services.check_income(user, consent=consent)
    call = ServiceCall.objects.get()
    assert (call.consent, call.service, call.outcome) == (consent, "income", "answered")


@pytest.mark.parametrize("service", CHECKS)
def test_no_reply_is_recorded(user, fail, service):
    fail(service, "no_reply")
    with pytest.raises(ServiceUnavailable):
        check(service, user)
    assert ServiceCall.objects.get().outcome == "no_reply"
    assert Consent.objects.count() == 1


def test_failures_of_the_checks(user, fail):
    fail("bureau", "no_history")
    report = check(Service.BUREAU, user)
    assert (report.score, report.months_history) == (None, 0)
    fail("bureau", "blacklisted")
    assert check(Service.BUREAU, user).is_blacklisted
    fail("income", "not_confirmed")
    assert not check(Service.INCOME, user).is_verified


def test_no_mocks_outside_development(user, settings):
    settings.OUTSIDE_MODE = "off"
    with pytest.raises(ServiceUnavailable):
        check(Service.BUREAU, user)


# --- Bank and wallet ---


@pytest.fixture
def lender(user):
    """Has Rs 500,000 in the bank."""
    MockPerson.objects.create(
        code="T-1",
        user=user,
        date_of_birth=date(1990, 1, 1),
        world={"bank": {"balance": 500_000, "average_balance": 1}},
    )
    return user


def pay(user, key="move-1", amount="1000.50", service=Service.BANK):
    services.request_payment(
        service,
        key=key,
        payer=services.bank_account(user),
        payee="lenders-escrow",
        amount=Decimal(amount),
    )


def messages(service=Service.BANK):
    return services.payment_messages(service)


def test_transfer_then_one_message(lender):
    pay(lender)
    pay(lender)  # a repeat with the same key does nothing
    assert messages() == [PaymentMessage("move-1", True, Decimal("1000.50"))]
    assert messages() == []
    bank = MockBank()
    assert bank.balance("lenders-escrow") == Decimal("1000.50")
    assert bank.balance(services.bank_account(lender)) == Decimal("498999.50")


def test_too_little_money_fails(lender):
    pay(lender, "a", "400000")
    pay(lender, "b", "200000")
    assert [m.succeeded for m in messages()] == [True, False]
    assert MockBank().balance("lenders-escrow") == 400_000


def test_failed_late_and_repeated(lender, fail):
    fail("bank", "failed")
    pay(lender, "a")
    assert [m.succeeded for m in messages()] == [False]
    fail("bank", "twice")
    pay(lender, "b")
    assert [m.key for m in messages()] == ["b", "b"]
    fail("bank", "late")
    pay(lender, "c")
    assert messages() == []
    from core.clock import today

    DemoClock.objects.create(date=today() + timedelta(days=1))
    assert [m.key for m in messages()] == ["c"]


def test_bank_does_not_answer(lender, fail):
    pay(lender)
    fail("bank", "no_reply")
    with pytest.raises(ServiceUnavailable):
        pay(lender, "b")
    with pytest.raises(ServiceUnavailable):
        messages()
    fail("bank", "")
    assert [m.key for m in messages()] == ["move-1"]


def test_wallet_is_separate_from_the_bank(lender, fail):
    fail("wallet", "failed")
    pay(lender, service=Service.WALLET)
    pay(lender)
    assert [m.succeeded for m in messages(Service.WALLET)] == [False]
    assert [m.succeeded for m in messages()] == [True]
