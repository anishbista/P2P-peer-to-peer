"""The charts of the dashboard: what a click shows, and to whom."""

import re
from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse

from loans.models import Loan
from los import services as los
from los.models import BorrowRequest, LendRequest
from los.tests.conftest import app, demo, mock_mode, person  # noqa: F401  (shared fixtures)
from market.tests.conftest import lender, listed  # noqa: F401
from money.tests.conftest import paid, running, signed  # noqa: F401
from portal import charts
from recovery.tests.conftest import defaulted, staff  # noqa: F401

D = Decimal
PAGE = reverse("portal:dashboard")


@pytest.fixture
def open_as(client, staff):  # noqa: F811
    """open_as("Finance", months=3) is the page as a new staff member with that role sees it."""

    def show(role="Reviewer", **chosen):
        client.force_login(staff(role))
        response = client.get(PAGE, chosen)
        assert response.status_code == 200
        return response

    return show


def test_without_loans(open_as):
    response = open_as()
    shown = response.content.decode()
    assert shown.count("No loans yet") == 4  # two cards and two charts
    assert "months-table" not in shown
    assert response.context["late_line"] == ""


def test_how_far_back(running, open_as):  # noqa: F811
    running()
    assert [len(open_as(months=m).context["columns"]) for m in ("3", "6", "12", "all")] == [
        3,
        6,
        12,
        1,
    ]
    for unknown in ("7", "-1", "x", ""):
        assert len(open_as(months=unknown).context["columns"]) == 12


def test_a_month_opens_its_loans(running, open_as):  # noqa: F811
    running()
    loan = Loan.objects.get()
    name = loan.borrower.registration.personal.full_name
    month = f"{loan.paid_out_on:%Y-%m}"
    response = open_as()
    assert name not in response.content.decode()
    assert f'href="?month={month}"' in response.content.decode()
    column = response.context["columns"][-1]
    assert (column["month"].lent, column["lent"]) == (100000, "100.00")
    # Finance too: they may open the page of a loan.
    response = open_as("Finance", month=month, months="3")
    shown = response.content.decode()
    assert name in shown
    assert reverse("portal:late-loan", args=[loan.pk]) in shown
    # A second click closes it, and keeps the rest of what was chosen.
    assert response.context["columns"][-1]["link"] == "?months=3"
    assert "No loan was paid out in this month." in open_as(month="2001-01").content.decode()


@pytest.mark.parametrize("text", ["", "x", "2027-13", "2027-1", "<b>", "2027-01-01"])
def test_a_wrong_month_is_no_month(open_as, text):
    assert "chosen_month" not in open_as(month=text).context


def test_a_stage_opens_its_requests(listed, open_as):  # noqa: F811
    listed()
    request = BorrowRequest.objects.get(status="LISTED")
    address = reverse("portal:request", args=["borrow", request.pk])
    response = open_as()
    assert address not in response.content.decode()
    counts = {stage["label"]: stage["count"] for stage in response.context["stages"]}
    assert counts["Looking for lenders"] == 1
    assert 'href="?stage=LISTED"' in response.content.decode()
    assert address in open_as(stage="LISTED").content.decode()
    assert "No request is here now." in open_as(stage="SIGNING").content.decode()
    assert "chosen_stage" not in open_as(stage="PAID_OUT").context


def test_finance_sees_only_how_many_requests(listed, open_as):  # noqa: F811
    listed()
    response = open_as("Finance", stage="LISTED")
    shown = response.content.decode()
    assert "Looking for lenders" in shown
    assert "chosen_stage" not in response.context
    assert 'href="?stage=' not in shown
    assert "/requests/" not in shown


def test_every_request_is_counted(listed, db):  # noqa: F811
    listed()
    for status, count in los.under_way().items():
        rows = [*BorrowRequest.objects.all(), *LendRequest.objects.all()]
        assert count == sum(row.status == status for row in rows) == len(los.waiting(status))
    assert set(charts.STAGES) == set(los.UNDER_WAY)


def test_late_loans(defaulted, open_as):  # noqa: F811
    defaulted()
    response = open_as()
    parts = {part["css"]: part for part in response.context["running"]}
    assert (parts["on-time"]["left"], parts["on-time"]["loans"]) == (0, 0)
    assert (parts["late-third"]["width"], parts["late-third"]["share"]) == ("100.00", D("100.0"))
    assert (
        sum(part["left"] for part in parts.values()) == response.context["shown"].figures.still_out
    )
    shown = response.content.decode()
    assert f'href="{reverse("portal:late")}?group=third" class="part late-third"' in shown
    assert re.fullmatch(r"M[\d.]+ [\d.]+( L[\d.]+ [\d.]+)*", response.context["late_line"])
    assert response.context["late_line"].endswith(" 0.00")  # 100% is the top


@pytest.mark.parametrize(
    ("most", "unit", "top", "words"),
    [
        ("1", "", "1.0", ["0", "0.2", "0.4", "0.6", "0.8", "1"]),
        ("10", "%", "10", ["0%", "2%", "4%", "6%", "8%", "10%"]),
        ("27.4", "%", "30", ["0%", "10%", "20%", "30%"]),
        ("7958.26", "", "8000", ["0", "2,000", "4,000", "6,000", "8,000"]),
        ("475000", "", "500000", ["0", "100K", "200K", "300K", "400K", "500K"]),
        ("1200000", "", "1500000", ["0", "0.5M", "1M", "1.5M"]),
    ],
)
def test_the_scale_is_round_and_high_enough(most, unit, top, words):
    scale = charts.axis(D(most), unit)
    assert scale.top == D(top) >= D(most)
    assert [text for _, text in scale.ticks] == words
    assert (scale.ticks[0][0], scale.ticks[-1][0]) == ("0.00", "100.00")


def test_the_line_stops_where_nothing_is_known():
    heights = ["0.00", "50.00", None, "100.00"]
    line = charts._line([{"late": height} for height in heights])
    assert line == "M12.50 100.00 L37.50 50.00 M87.50 0.00"


def test_the_address_keeps_what_was_chosen():
    choice = charts.Choice("6", date(2027, 3, 1), "LISTED")
    assert choice.link() == "?months=6&month=2027-03&stage=LISTED"
    assert choice.link(stage="") == "?months=6&month=2027-03"
    assert charts.Choice("12", None, "").link() == "?"
