"""Bank balances: what an Admin sets decides whether the next payment works."""

from decimal import Decimal

import pytest
from django.urls import reverse

from core.exceptions import DomainError
from core.models import AuditLog
from demo import services as tools
from integrations.models import MockBalance
from integrations.outside.mocks import MockBank
from los.tests.conftest import app, demo, mock_mode, person  # noqa: F401  (shared fixtures)

D = Decimal
PAGE, ALL = reverse("portal:balances"), reverse("portal:balance-all")


@pytest.fixture
def admin(staff_client):
    return staff_client("Admin")


def text(response):
    assert response.status_code == 200
    return response.content.decode()


def one(user):
    return reverse("portal:balance-set", args=[user.registration.pk])


def pay(user, amount, key="k"):
    bank = MockBank()
    bank.pay(key=key, payer=f"user-{user.pk}", payee="lenders-escrow", amount=D(amount))
    return [message.succeeded for message in bank.messages()]


@pytest.mark.parametrize("role", ["Reviewer", "Finance", "Auditor"])
def test_only_admins(staff_client, role):
    client = staff_client(role)
    assert client.get(PAGE).status_code == 403
    assert client.post(ALL, {"amount": "1", "sure": "on"}).status_code == 403
    assert not MockBalance.objects.exists()


def test_set_one_balance(admin, person):  # noqa: F811
    sita, maya = person("DEMO-B01"), person("DEMO-B06")
    before = tools.balance_of(maya)
    page = text(admin.post(one(sita), {"amount": "1500.50"}, follow=True))
    assert "Sita Demo has NPR 1,500.50 at the bank now." in page
    assert (tools.balance_of(sita), tools.balance_of(maya)) == (D("1500.50"), before)
    line = AuditLog.objects.get(action="demo.balance")
    assert (line.target, line.new_value) == (f"User {sita.pk}", "1500.50")
    assert "NPR 1,500.50" in text(admin.get(PAGE, {"q": "Sita"}))


def test_payments_follow_the_balance(admin, person):  # noqa: F811
    sita = person("DEMO-B01")
    assert pay(sita, "100", "before") == [True]
    admin.post(one(sita), {"amount": "1000"})
    assert tools.balance_of(sita) == 1000  # the payment before it does not count again
    assert pay(sita, "1000.01", "too much") == [False]
    assert pay(sita, "400", "fits") == [True]
    assert tools.balance_of(sita) == 600
    admin.post(one(sita), {"amount": "0"})
    assert pay(sita, "0.01", "nothing left") == [False]
    assert MockBalance.objects.filter(user=sita).count() == 2  # the old one stays


def test_the_same_for_everyone(admin, person):  # noqa: F811
    sita, maya = person("DEMO-B01"), person("DEMO-B06")
    assert "This field is required" in text(admin.post(ALL, {"amount": "5000"}))
    assert not MockBalance.objects.exists()
    page = text(admin.post(ALL, {"amount": "5000", "sure": "on"}, follow=True))
    assert "Every user has NPR 5,000.00 at the bank now." in page
    assert (tools.balance_of(sita), tools.balance_of(maya)) == (5000, 5000)
    assert AuditLog.objects.filter(action="demo.balance").count() == 1


@pytest.mark.parametrize("amount", ["-1", "1.234", "abc", "", "1e20", "NaN"])
def test_strange_amounts(admin, person, amount):  # noqa: F811
    assert 'class="errorlist' in text(admin.post(one(person("DEMO-B01")), {"amount": amount}))
    assert not MockBalance.objects.exists()


def test_seen_while_the_bank_does_not_answer(admin, person, fail):  # noqa: F811
    person("DEMO-B01")
    fail("bank", "no_reply")
    assert "Sita Demo" in text(admin.get(PAGE))


def test_not_on_a_real_platform(admin, person, settings):  # noqa: F811
    sita = person("DEMO-B01")
    settings.DEMO_TOOLS = False
    assert admin.get(PAGE).status_code == 403
    with pytest.raises(DomainError):
        tools.set_balance([sita], D(1), actor=sita, about="x")


def test_the_credit_check_does_not_see_it(admin, person):  # noqa: F811
    sita = person("DEMO-B01")
    from integrations.services import demo_reports

    before = demo_reports(sita)
    admin.post(one(sita), {"amount": "0"})
    assert demo_reports(sita) == before
