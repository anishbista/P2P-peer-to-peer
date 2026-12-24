import re

from django.urls import reverse

from los.tests.conftest import app, demo, mock_mode, person  # noqa: F401  (shared fixtures)
from market.tests.conftest import lender, listed  # noqa: F401
from money.tests.conftest import paid, pay_next, running, signed  # noqa: F401
from recovery.models import WriteOff
from recovery.tests.conftest import defaulted, months, staff  # noqa: F401

PAGE = reverse("portal:late")


def text(response):
    assert response.status_code == 200
    return response.content.decode()


def test_who_may_open_it(client, staff, db):  # noqa: F811
    assert client.get(PAGE).status_code == 302
    for role, code in (("Auditor", 403), ("Reviewer", 200), ("Finance", 200), ("Admin", 200)):
        client.force_login(staff(role))
        assert client.get(PAGE).status_code == code
    assert "No loan is late by 1 to 30 days." in text(client.get(PAGE))


def test_the_groups(running, staff_client):  # noqa: F811
    running()
    browser = staff_client("Reviewer")
    for clicks, label in [(5, "1 to 30 days"), (1, "31 to 90 days"), (1, "More than 90 days")]:
        months(clicks)
        page = text(browser.get(PAGE))  # opens the group that has a loan
        chosen = re.search(r'aria-current="true"><strong>1</strong>([^<]+)', page)
        assert chosen.group(1) == label
        assert "Maya Demo" in page
        assert "NPR 75,925.71" in page
    empty = text(browser.get(PAGE, {"group": "first"}))
    assert "Maya Demo" not in empty
    assert browser.get(PAGE, {"group": "x", "page": "9"}).status_code == 200


def test_one_asks_and_another_approves(defaulted, staff, client):  # noqa: F811
    maya, _, loan = defaulted()
    first, second = staff("Reviewer"), staff("Finance")
    page_url = reverse("portal:late-loan", args=[loan.pk])
    client.force_login(first)
    page = text(client.get(page_url))
    assert "Ask to write off" in page
    assert page.count("NPR 18,981.4") == 4
    assert "a reason" in text(client.post(reverse("portal:late-ask", args=[loan.pk]), follow=True))
    client.post(reverse("portal:late-ask", args=[loan.pk]), {"reason": "No answer"})
    page = text(client.get(page_url))
    assert "another person must approve it" in page
    assert "Approve the write-off" not in page
    approve = reverse("portal:late-approve", args=[loan.pk, WriteOff.objects.get().pk])
    alone = text(client.post(approve, {"amount": "75925.71"}, follow=True))
    assert "Another person must approve what you asked for." in alone

    client.force_login(second)
    assert "Waiting for a second person" in text(client.get(PAGE))
    page = text(client.get(page_url))
    amount = re.search(r'name="amount" value="([^"]+)"', page).group(1)
    assert "Look at the amount again" in text(client.post(approve, {"amount": "x"}, follow=True))
    page = text(client.post(approve, {"amount": amount}, follow=True))
    assert "Written off. The borrower" in page
    assert "Still lost" in page
    assert "Maya Demo" in text(client.get(PAGE, {"group": "written_off"}))
    pay_next(maya)
    assert "Paid" in text(client.get(page_url))


def test_turning_it_down(defaulted, staff, client):  # noqa: F811
    _, _, loan = defaulted()
    client.force_login(staff())
    client.post(reverse("portal:late-ask", args=[loan.pk]), {"reason": "No answer"})
    client.force_login(staff())
    reject = reverse("portal:late-reject", args=[loan.pk, WriteOff.objects.get().pk])
    page = text(client.post(reject, {"reason": "Wait a month"}, follow=True))
    assert "The loan stays as it is" in page
    assert "Wait a month" in page
    assert "Ask to write off" in page


def test_an_unknown_loan(staff_client):
    unknown = "00000000-0000-0000-0000-000000000000"
    browser = staff_client("Finance")
    assert browser.get(reverse("portal:late-loan", args=[unknown])).status_code == 404
    assert browser.post(reverse("portal:late-ask", args=[unknown])).status_code == 404
