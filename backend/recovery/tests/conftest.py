import pytest

from demo import services as demo_tools
from loans.models import Loan
from los.tests.conftest import app, demo, mock_mode, person  # noqa: F401  (shared fixtures)
from market.tests.conftest import lender, listed  # noqa: F401
from money.tests.conftest import paid, running, send_to_mifos, signed  # noqa: F401
from recovery import services


def months(count):
    for _ in range(count):
        demo_tools.move_clock(months=1, actor=None)


@pytest.fixture
def staff(django_user_model):
    """staff("Reviewer") gives a new staff member with that role."""
    from django.contrib.auth.models import Group

    def make(role="Reviewer"):
        name = f"staff-{django_user_model.objects.count()}"
        user = django_user_model.objects.create_user(name, password="x", is_staff=True)
        user.groups.add(Group.objects.get(name=role))
        return user

    return make


@pytest.fixture
def defaulted(running):  # noqa: F811
    """Maya paid three instalments and stopped: (maya, lenders, loan), 91 days late or more."""

    def make(*args, **kwargs):
        maya, lenders = running(*args, **kwargs)
        months(7)
        return maya, lenders, Loan.objects.get(borrower=maya.user)

    return make


@pytest.fixture
def written_off(defaulted, staff):
    def make():
        maya, lenders, loan = defaulted()
        asked = services.ask_write_off(loan, reason="No answer", actor=staff())
        services.approve_write_off(asked.pk, amount=asked.amount, actor=staff("Finance"))
        send_to_mifos()
        loan.refresh_from_db()
        return maya, lenders, loan

    return make
