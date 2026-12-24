from datetime import date
from decimal import Decimal
from io import StringIO

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.core.management import CommandError, call_command

from core.clock import add_months
from core.services import update_settings
from integrations import services
from integrations.mifos import get_client
from integrations.mifos.interface import MifosRefused
from integrations.models import MockMifosRecord

pytestmark = pytest.mark.django_db


def preview(amount, rate, months, start=date(2026, 12, 23)):
    return services.preview_schedule(
        amount=Decimal(amount), rate_pct=Decimal(rate), months=months, start=start
    )


# Live Mifos 1.16.1 gave exactly these numbers on 2026-12-23.
@pytest.mark.parametrize(
    ("amount", "rate", "months", "monthly", "interest", "last"),
    [
        ("100000", "10", 12, "8791.59", "5499.05", "8791.56"),
        ("50000", "10", 36, "1613.36", "8080.95", "1613.35"),
        ("200000", "9.5", 24, "9182.90", "20389.58", "9182.88"),
        ("10000", "10", 3, "3389.04", "167.13", "3389.05"),
        ("12000", "0", 12, "1000.00", "0.00", "1000.00"),
    ],
)
def test_schedule_matches_mifos(amount, rate, months, monthly, interest, last):
    schedule = preview(amount, rate, months)
    assert schedule.monthly_amount == Decimal(monthly)
    assert schedule.total_interest == Decimal(interest)
    assert schedule.instalments[-1].amount == Decimal(last)
    assert schedule.instalments[-1].balance == 0
    assert sum(item.principal for item in schedule.instalments) == Decimal(amount)
    assert not MockMifosRecord.objects.exists()


def test_due_dates_keep_the_day_or_use_the_last_one():
    dates = [item.due_date for item in preview("50000", "10", 3, date(2026, 12, 31)).instalments]
    assert dates == [date(2027, 1, 31), date(2027, 2, 28), date(2027, 3, 31)]
    assert add_months(date(2028, 1, 31), 1) == date(2028, 2, 29)
    assert add_months(date(2026, 11, 30), 1) == date(2026, 12, 30)


def test_setup_twice_leaves_one_of_each():
    first, second = StringIO(), StringIO()
    call_command("setup_mifos", stdout=first)
    call_command("setup_mifos", stdout=second)
    assert first.getvalue().count("Created") == 7
    assert second.getvalue().count("Already there") == 7
    assert MockMifosRecord.objects.count() == 7


def test_setup_uses_the_settings_in_force():
    services.setup_mifos()
    product = MockMifosRecord.objects.get(kind="loan_product")
    assert product.data["max_rate_pct"] == "10.00"
    update_settings({("", "max_term_months"): "24"}, actor=None)
    services.setup_mifos()
    product.refresh_from_db()
    assert product.data["max_term_months"] == 24


def test_setup_says_when_mifos_does_not_answer(fail):
    fail("mifos", "no_reply")
    with pytest.raises(CommandError):
        call_command("setup_mifos")
    assert services.mifos_status()[0] is None


def test_unknown_mode_is_an_error(settings):
    settings.MIFOS_MODE = "liev"
    with pytest.raises(ImproperlyConfigured):
        get_client()


# Live Mifos 1.16.1 gave exactly these numbers for NPR 200,000 paid out on 23 December 2026.
@pytest.mark.parametrize(
    ("on", "paid", "principal", "interest"),
    [
        (date(2026, 12, 23), 0, "200000.00", "0.00"),
        (date(2026, 12, 24), 0, "200000.00", "53.76"),
        (date(2027, 2, 1), 0, "200000.00", "2112.03"),
        (date(2027, 2, 5), 0, "200000.00", "2309.97"),
        (date(2027, 2, 5), 1, "184083.49", "643.30"),
    ],
)
def test_payoff_matches_mifos(on, paid, principal, interest):
    loan = {"amount": "200000", "rate_pct": "10", "months": 12, "date": "2026-12-23"}
    MockMifosRecord.objects.create(
        kind="loan", reference="one", data=loan | {"stage": "active", "paid": paid}
    )
    payoff = services.payoff_in_mifos("one", on)
    assert (payoff.principal, payoff.interest) == (Decimal(principal), Decimal(interest))


def test_no_payoff_for_a_loan_that_is_not_there():
    with pytest.raises(MifosRefused):
        services.payoff_in_mifos("nothing", date(2027, 2, 5))
