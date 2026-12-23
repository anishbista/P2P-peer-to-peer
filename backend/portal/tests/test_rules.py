import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from cde import services as cde
from cde.models import Decision
from cde.tests.conftest import admins, borrowers  # noqa: F401  (shared fixtures)
from integrations import services as integrations

RULES = reverse("portal:rules")


@pytest.fixture(autouse=True)
def mock_mode(settings):
    settings.MIFOS_MODE = "mock"


@pytest.fixture
def admin(staff_client):
    return staff_client("Admin")


def text(response):
    assert response.status_code == 200
    return response.content.decode()


def test_all_rules_are_shown(admin):
    page = text(admin.get(RULES))
    for number in range(1, 26):
        assert f"R{number:02d}, from:" in page
    assert "25 of at most 25" in page
    assert "at least 721" in page  # from the settings
    assert "between 3 and 36 months" in page
    assert "Version 1" in page
    assert "The first rules" in text(admin.get(reverse("portal:rules-version", args=[1])))
    assert admin.get(reverse("portal:rules-version", args=[9])).status_code == 404


def test_one_admin_asks_and_another_approves(admin, client, borrowers, admins):  # noqa: F811
    page = reverse("portal:rules-change", args=["R12"])
    assert "Enough credit history" in text(admin.get(page))
    response = admin.post(page, {"active": "on", "limit": "48", "note": "Safer"}, follow=True)
    shown = text(response)
    assert "R12 Enough credit history, At least (months): 3 → 48" in shown
    assert (
        shown.count("<strong>Different</strong>") == 6
    )  # Maya, Bikash and Kiran, in both scenarios
    assert "another Admin must approve it" in shown
    change = cde.waiting_change()
    approve = reverse("portal:rules-approve", args=[change.pk])
    assert "Another Admin must approve" in text(admin.post(approve, follow=True))
    assert cde.active_rules().version == 1

    client.force_login(admins[1])
    assert "A change is waiting" in text(client.get(RULES))
    page = text(client.post(approve, follow=True))
    assert "Version 2" in page
    assert "at least 48 months" in page
    old = text(client.get(reverse("portal:rules-version", args=[1])))
    assert "at least 3 months" in old
    # A second press, or an old tab
    assert "already decided" in text(client.post(approve, follow=True))


def test_reject_and_switch_off(admin):
    admin.post(reverse("portal:rules-change", args=["R14"]), {"limit": "5", "note": "Try"})
    change = cde.waiting_change()
    assert change.changes == ["R14 Not applying everywhere: switched off"]
    reject = reverse("portal:rules-reject", args=[change.pk])
    assert "Give a reason." in text(admin.post(reject, follow=True))
    page = text(admin.post(reject, {"reason": "Mistake"}, follow=True))
    assert "Rejected: Mistake" in page
    assert "Version 2" not in page


def test_mistakes_are_shown_at_the_field(admin):
    page = reverse("portal:rules-change", args=["R17"])
    response = admin.post(page, {"active": "on", "limit": "120", "note": "More"})
    assert "must be between 0 and 100" in text(response)
    assert response.context["form"].errors["limit"]
    # R04's number belongs to the settings
    assert "comes from the" in text(admin.get(reverse("portal:rules-change", args=["R04"])))
    assert admin.get(reverse("portal:rules-change", args=["R99"])).status_code == 404


def test_try_a_person(admin, borrowers, fail):  # noqa: F811
    page = reverse("portal:rules-try")
    assert "Sita Demo" in text(admin.get(page))
    query = {"person": "DEMO-B02", "scenario": "LEGAL_CAP"}
    response = admin.get(page, query)
    shown = text(response)
    assert len(response.context["result"].rules) == 25
    assert "Your credit score is below the level needed today." in shown
    assert "NPR 150,000 for 12 months" in shown
    assert "NPR 13,187.38 a month" in shown
    shown = text(admin.get(page, query | {"scenario": "CAP_LIFTED"}))
    assert "NPR 243,000" in shown
    assert "13% a year" in shown
    shown = text(admin.get(page, query | {"amount": "600000", "term_months": "40"}))
    assert "This loan would take you over your borrowing limit." in shown
    assert "The loan must run between 3 and 36 months." in shown
    assert admin.get(page, query | {"person": "CROWD"}).context["form"].errors["person"]
    fail("income", "no_reply")
    assert "No decision:" in text(admin.get(page, query))
    assert not Decision.objects.exists()


def test_pages_without_demo_people(admin, settings):
    assert "no demo people yet" in text(admin.get(reverse("portal:rules-try")))
    settings.DEMO_TOOLS = False
    assert admin.get(reverse("portal:rules-try")).status_code == 403
    assert "Try a person" not in text(admin.get(RULES))


def test_other_staff_may_not_open_them(staff_client):
    client = staff_client("Reviewer", "Finance", "Auditor")
    for name, args in [
        ("rules", []),
        ("rules-try", []),
        ("rules-version", [1]),
        ("rules-change", ["R12"]),
        ("rules-request", [1]),
        ("rules-approve", [1]),
        ("rules-reject", [1]),
    ]:
        assert client.post(reverse(f"portal:{name}", args=args)).status_code == 403, name


def test_deleting_a_user_with_a_decision_explains_itself(staff_client, borrowers):  # noqa: F811
    sita = borrowers["DEMO-B01"]
    given = {s: integrations.give_consent(sita.user, s, "To test") for s in ("bureau", "income")}
    given["bank"] = integrations.give_consent(sita.user, "bank", "To test")
    cde.decide_for(sita.user, amount=sita.amount, term_months=12, consents=given)
    page = reverse("portal:user-delete", args=[sita.user.registration.pk])
    response = staff_client("Reviewer").post(page, follow=True)
    assert "Deactivate the user instead." in text(response)
    assert get_user_model().objects.filter(pk=sita.user.pk).exists()
