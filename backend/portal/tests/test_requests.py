import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from agreements.models import Agreement
from core.models import AuditLog
from core.services import set_roles, switch_scenario, update_settings
from los import services as los
from los.models import RequestDocument
from los.tests.conftest import app, demo, mock_mode, person  # noqa: F401  (shared fixtures)
from los.tests.test_staff import PDF, ask, picture, reviewer, send_answer  # noqa: F401

LIST = reverse("portal:requests")


def url(request, page="request"):
    return reverse(f"portal:{page}", args=[request.kind, request.pk])


def text(response):
    assert response.status_code == 200
    return response.content.decode()


@pytest.fixture
def staff(staff_client):
    return staff_client("Reviewer")


def test_only_reviewers_and_admins(ask, client, staff_client):  # noqa: F811
    _, request = ask("DEMO-B03")
    pages = [LIST, url(request)]
    assert all(client.get(page).status_code == 302 for page in pages)
    client.force_login(request.user)  # app users are no staff
    assert all(client.get(page).status_code == 302 for page in pages)
    auditor = staff_client("Auditor", "Finance")
    assert all(auditor.get(page).status_code == 403 for page in pages)
    for action in ("approve", "ask", "decline", "again"):
        response = auditor.post(url(request, f"request-{action}"), {"reason": "x", "amount": "1"})
        assert response.status_code == 403


def test_the_list(ask, staff):  # noqa: F811
    assert "Nothing is waiting for staff" in text(staff.get(LIST))
    for code in ("DEMO-B01", "DEMO-L01", "DEMO-B07", "DEMO-B03", "DEMO-L02", "DEMO-L03"):
        ask(code)
    page = text(staff.get(LIST))
    names = ["Nirmala Demo", "Anita Demo", "Laxmi Demo", "Nabin Demo"]
    assert [page.index(name) for name in names] == sorted(page.index(name) for name in names)
    assert "Sita Demo" not in page
    assert "Prakash Demo" not in page
    for reason in (
        "Our team checks every request above NPR 300,000.",
        "There is too little credit history to score you automatically.",
        "For more than NPR 300,000 we ask where the money comes from.",
        "This phone is linked to another account.",
    ):
        assert reason in page


def test_a_borrow_request(ask, staff):  # noqa: F811
    _, request = ask("DEMO-B03", amount="60000")
    page = text(staff.get(url(request)))
    for number in range(1, 26):
        assert f">R{number:02d}<" in page
    assert "can owe at most NPR 50,000 in total" in page
    assert 'max="50000.00"' in page
    # What may never count is not shown: docs/CDE_RULES.md, "Never use these"
    personal = request.user.registration.personal
    assert personal.district not in page
    assert "gender" not in page.lower()

    too_much = staff.post(
        url(request, "request-approve"), {"amount": "60000", "reason": "Fine"}, follow=True
    )
    assert "You can approve at most NPR 50,000." in text(too_much)
    done = staff.post(
        url(request, "request-approve"), {"amount": "50000", "reason": "Fine"}, follow=True
    )
    assert "Nothing is waiting for staff" in text(done)
    page = text(staff.get(url(request)))
    assert "Your decision" not in page
    assert "NPR 50,000 of NPR 60,000. Fine" in page
    late = staff.post(url(request, "request-decline"), {"reason": "No"}, follow=True)
    assert "no longer waiting for staff" in text(late)


@pytest.mark.parametrize("amount", ["", "abc", "1.234", "NaN"])
def test_a_wrong_amount(ask, staff, amount):  # noqa: F811
    _, request = ask("DEMO-B03")
    data = {"amount": amount, "reason": "Fine"}
    page = text(staff.post(url(request, "request-approve"), data, follow=True))
    assert "Enter an amount" in page
    assert "Your decision" in page


def test_a_lend_request_with_a_question(ask, staff, private_media):  # noqa: F811
    laxmi, request = ask("DEMO-L02")
    page = text(staff.get(url(request)))
    for code in ("L1", "L2", "L3", "L4", "L5"):
        assert f">{code}<" in page
    assert "NPR 400,000, without staff up to NPR 300,000" in page
    page = text(staff.post(url(request, "request-ask"), {"text": "From where?"}, follow=True))
    assert "Nothing is waiting for staff" in page
    assert "Laxmi Demo" in text(staff.get(LIST, {"status": "NEEDS_INFO"}))
    assert "after the user answers" in text(staff.get(url(request)))

    send_answer(laxmi, request, "<b>Land</b>", [("a.pdf", PDF), ("b.png", picture())])
    page = text(staff.get(url(request)))
    assert "&lt;b&gt;Land&lt;/b&gt;" in page
    pdf, png = RequestDocument.objects.all()
    assert not AuditLog.objects.filter(action="request.file_opened").exists()
    response = staff.get(reverse("portal:request-file", args=[pdf.pk]))
    assert b"".join(response.streaming_content) == PDF
    assert response["Content-Disposition"].startswith("attachment")
    assert "no-store" in response["Cache-Control"]
    assert staff.get(reverse("portal:request-file", args=[png.pk]))["Content-Type"] == "image/png"
    line = AuditLog.objects.filter(action="request.file_opened").last()
    assert (line.actor, line.target) == ("staff-member", f"File {pdf.pk} of {request}")
    assert staff.get(reverse("portal:request-file", args=[999])).status_code == 404


def test_files_are_for_reviewers_only(ask, client, staff_client, reviewer, private_media):  # noqa: F811
    laxmi, request = ask("DEMO-L02")
    los.ask_question(request, text="Why?", actor=reviewer)
    send_answer(laxmi, request, files=[("a.pdf", PDF)])
    page = reverse("portal:request-file", args=[RequestDocument.objects.get().pk])
    assert client.get(page).status_code == 302
    assert laxmi.client.get(page).status_code == 302
    assert staff_client("Finance").get(page).status_code == 403
    assert not AuditLog.objects.filter(action="request.file_opened").exists()


def test_a_scenario_switch_asks_for_a_new_check(ask, staff):  # noqa: F811
    _, request = ask("DEMO-B07")
    switch_scenario("CAP_LIFTED", actor=None)
    page = text(staff.get(url(request)))
    assert "Run the credit check again" in page
    assert "Amount to approve" not in page
    page = text(staff.post(url(request, "request-again"), follow=True))
    assert "Amount to approve" in page


def test_always_on_the_page(ask, staff):  # noqa: F811
    update_settings({("", "lend_approval_mode"): "ALWAYS"}, actor=None)
    ask("DEMO-L01")
    page = text(staff.get(LIST))
    assert "Prakash Demo" in page
    assert "Our team checks every request at the moment." in page


def test_unknown_addresses(staff, ask):  # noqa: F811
    _, request = ask("DEMO-B03")
    assert staff.get(reverse("portal:request", args=["lend", request.pk])).status_code == 404
    assert staff.get(reverse("portal:request", args=["other", request.pk])).status_code == 404
    lend = ask("DEMO-L02")[1]
    assert staff.post(url(lend, "request-again")).status_code == 404


def test_pledges_on_the_request_pages(ask, staff):  # noqa: F811
    _, request = ask("DEMO-B01")
    lender, lend_request = ask("DEMO-L01")
    assert "Pledges" not in text(staff.get(url(request)))
    data = {"amount": "25000", "accepts_risk": True}
    assert lender.post(f"listings/{request.listing.pk}/pledges/", data).status_code == 201
    page = text(staff.get(url(request)))
    assert "NPR 25,000 of NPR 200,000" in page
    assert "Prakash Demo" in page
    assert url(lend_request) in page
    assert "Sita Demo" in text(staff.get(url(lend_request)))


def test_the_agreement_on_the_request_page(ask, staff):  # noqa: F811
    maya, request = ask("DEMO-B06", amount="25000")
    lender, _ = ask("DEMO-L01")
    data = {"amount": "25000", "accepts_risk": True}
    lender.post(f"listings/{request.listing.pk}/pledges/", data)
    agreement = Agreement.objects.get()
    assert "Not made yet" in text(staff.get(url(request)))
    maya.get(f"agreements/{agreement.pk}/")  # makes the file
    page = text(staff.get(url(request)))
    for words in ("Prakash Demo", "Lender 1", "0 of 2", "Not signed yet", "Unchanged"):
        assert words in page
    link = reverse("portal:request-agreement", args=[agreement.pk])
    assert link in page

    response = staff.get(link)
    assert response["Content-Type"] == "application/pdf"
    assert "no-store" in response["Cache-Control"]
    assert AuditLog.objects.filter(action="agreement.file_opened").count() == 1
    agreement.refresh_from_db()
    with open(agreement.file.path, "ab") as file:
        file.write(b"x")
    assert "has changed since it was made" in text(staff.get(url(request)))
    assert staff.get(link).status_code == 404
    set_roles(get_user_model().objects.get(is_staff=True), ["Auditor"], actor=None)
    assert staff.get(link).status_code == 403
