from datetime import date, timedelta
from io import StringIO

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from accounts import services as accounts
from core.clock import today
from core.exceptions import DomainError
from core.models import AuditLog, DemoClock, Role
from core.services import platform_settings, roles_of, switch_scenario, update_settings
from demo import people, services
from integrations import services as integrations
from integrations.models import (
    Consent,
    MifosCustomer,
    MockMifosRecord,
    MockPayment,
    MockPerson,
    OutboxItem,
    ServiceCall,
)
from integrations.outside.interface import Service
from portal import services as portal
from registration import services as registration
from registration.exceptions import RegistrationError
from registration.models import Application, NidDocument


@pytest.fixture(autouse=True)
def mock_mode(settings):
    settings.MIFOS_MODE = "mock"


@pytest.fixture
def demo(db, monkeypatch):
    """The people with a story, and a small crowd: loading all 300 would slow every test."""
    everyone = [
        p
        for p in people.demo_people()
        if p.code.startswith("DEMO-") or p.code in ("CROWD-B001", "CROWD-L001")
    ]
    monkeypatch.setattr(services, "demo_people", lambda: everyone)
    services.load_demo()
    return everyone


def person(code):
    return MockPerson.objects.get(code=code).user


def mifos_date():
    return integrations.mifos_status()[0].business_date


def test_everybody_is_loaded_once(db):
    out = StringIO()
    call_command("load_demo", stdout=out)
    assert "added: 319" in out.getvalue()
    assert services.load_demo() == 0
    for prefix, role, count in [
        ("DEMO-B", Role.BORROWER, 6),  # and Kiran, who has no role
        ("DEMO-L", Role.LENDER, 12),
        ("CROWD-B", Role.BORROWER, 200),
        ("CROWD-L", Role.LENDER, 100),
    ]:
        users = get_user_model().objects.filter(mock_person__code__startswith=prefix)
        assert users.filter(groups__name=role).count() == count, prefix
    assert OutboxItem.objects.count() == 318


def test_crowd_is_always_the_same():
    first = people.demo_people()
    people.demo_people.cache_clear()
    assert people.demo_people() == first
    for field in ("code", "phone", "nid_number"):
        assert len({getattr(p, field) for p in first}) == 319, field


def test_demo_people_return_their_seed_data_twice(demo):
    for spec in demo:
        user = person(spec.code)
        answers = []
        for _ in range(2):
            consents = {s: integrations.give_consent(user, s, "To test") for s in Service}
            answers.append(
                (
                    integrations.check_bureau(user, consent=consents[Service.BUREAU]),
                    integrations.check_income(user, consent=consents[Service.INCOME]),
                    integrations.check_bank_account(user, consent=consents[Service.BANK]),
                )
            )
        assert answers[0] == answers[1]
        bureau, income, bank = answers[0]
        assert vars(bureau) == spec.world["bureau"]
        assert vars(income) == spec.world["income"]
        assert vars(bank).items() <= spec.world["bank"].items()


def test_kiran_is_stopped_at_the_id_check(demo):
    kiran = person("DEMO-B05")
    application = registration.get_application(kiran)
    assert (application.status, registration.current_step(application)) == (
        "in_progress",
        "nid_confirm",
    )
    assert [(c.service, c.outcome) for c in ServiceCall.objects.filter(user=kiran)] == [
        ("national_id", "mismatch")
    ]
    assert Consent.objects.get(user=kiran).service == "national_id"
    with pytest.raises(RegistrationError):
        registration.submit(kiran, declaration_accepted=True)
    assert not OutboxItem.objects.filter(payload__user_id=kiran.pk).exists()


def test_a_demo_person_can_sign_in(demo):
    sita = person("DEMO-B01")
    token, _ = accounts.login(phone=sita.username, password=services.DEMO_PASSWORD)
    assert token.user == sita
    assert roles_of(sita) == {"Borrower"}
    assert sita.registration.personal.full_name == "Sita Demo"
    born = sita.registration.personal.date_of_birth
    assert (today() - born).days // 365.25 == 29


def test_clock_moves_us_and_mifos(demo):
    start = timezone.localdate()
    services.move_clock(actor=None)
    assert today() == mifos_date() == start + timedelta(days=1)
    DemoClock.objects.update(date=date(2027, 1, 31))
    services.move_clock(months=1, actor=None)
    assert today() == mifos_date() == date(2027, 2, 28)
    ends = MockMifosRecord.objects.filter(kind="end_of_day")
    assert [e.data["business_date"] for e in ends][-1] == "2027-02-28"
    entry = AuditLog.objects.first()
    assert (entry.action, entry.old_value, entry.new_value) == (
        "demo.clock",
        "2027-01-31",
        "2027-02-28",
    )


@pytest.mark.parametrize(
    ("start", "expected"),
    [
        (date(2027, 1, 24), [date(2027, 2, 24), date(2027, 3, 24), date(2027, 4, 24)]),
        (date(2027, 1, 31), [date(2027, 2, 28), date(2027, 3, 31), date(2027, 4, 30)]),
        (date(2027, 1, 30), [date(2027, 2, 28), date(2027, 3, 31), date(2027, 4, 30)]),
        (date(2027, 12, 31), [date(2028, 1, 31), date(2028, 2, 29), date(2028, 3, 31)]),
    ],
)
def test_next_month_never_falls_behind(db, start, expected):
    """Or a loan paid out on the 31st would have nothing due when its month is over."""
    integrations.setup_mifos()
    DemoClock.objects.create(date=start)
    seen = []
    for _ in expected:
        services.move_clock(months=1, actor=None)
        seen.append(today())
    assert seen == expected


def test_clock_stays_when_mifos_does_not_answer(db, fail):
    fail("mifos", "no_reply")
    with pytest.raises(DomainError):
        services.move_clock(actor=None)
    assert not DemoClock.objects.exists()
    fail("mifos", "")
    assert today() == mifos_date() == timezone.localdate()


def test_failures_are_checked_and_logged(db):
    services.set_failures({"bank": "late", "sms": ""}, actor=None)
    with pytest.raises(DomainError):
        services.set_failures({"bank": "explode"}, actor=None)
    with pytest.raises(DomainError):
        services.set_failures({"weather": "no_reply"}, actor=None)
    services.set_failures({"bank": ""}, actor=None)
    changes = [(e.target, e.old_value, e.new_value) for e in AuditLog.objects.all()][::-1]
    assert changes == [("bank", None, "late"), ("bank", "late", None)]


def test_reset_puts_everything_back(
    demo, user, fail, private_media, django_capture_on_commit_callbacks
):
    """`user` signed up without us, so nothing of theirs may change."""
    registration.save_personal(user, **services._personal(demo[0]))
    own = Application.objects.get(user=user)
    integrations.send_outbox()
    before = {row.code: (row.user_id, row.world) for row in MockPerson.objects.all()}
    customers = dict(MifosCustomer.objects.values_list("user_id", "client_id"))
    photos = len(list(private_media.rglob("*.png")))

    sita, ramesh = person("DEMO-B01"), person("DEMO-B02")
    portal.change_phone(sita.registration, actor=None, phone="9800000009")
    personal = services._personal(demo[0]) | {"middle_name": "", "last_name": "Changed"}
    portal.save_section(sita.registration, "personal", actor=None, **personal)
    integrations.give_consent(sita, Service.BUREAU, "To test")
    portal.set_active(ramesh.registration, actor=None, active=False)
    with django_capture_on_commit_callbacks(execute=True):  # photos go after the commit
        portal.delete_user(person("DEMO-L01").registration, actor=None)
    accounts.login(phone="9790000206", password=services.DEMO_PASSWORD)
    integrations.request_payment(Service.BANK, key="a", payer="x", payee="y", amount=1)
    switch_scenario("CAP_LIFTED", actor=None)
    update_settings({("", "min_pledge"): "2000"}, actor=None)
    services.move_clock(months=1, actor=None)
    fail("mifos", "refused")
    integrations.send_outbox()
    fail("bank", "late")
    lines = AuditLog.objects.count()

    with django_capture_on_commit_callbacks(execute=True):
        services.reset_demo(actor=None)
    integrations.send_outbox()

    assert today() == mifos_date() == timezone.localdate()
    now = platform_settings()
    assert (now["active_scenario"], now["min_pledge"]) == ("LEGAL_CAP", 1000)
    assert not services.overview()["failing"]
    assert not MockPayment.objects.exists()
    after = {row.code: (row.user_id, row.world) for row in MockPerson.objects.all()}
    back = after.pop("DEMO-L01")
    gone = before.pop("DEMO-L01")
    assert (back[1], after) == (gone[1], before)
    assert back[0] != gone[0]
    sita.refresh_from_db()
    ramesh.refresh_from_db()
    assert (sita.username, ramesh.is_active) == ("+9779790000101", True)
    assert Application.objects.get(user=sita).personal.full_name == "Sita Demo"
    assert set(Consent.objects.values_list("user", flat=True)) == {person("DEMO-B05").pk}
    assert not get_user_model().objects.filter(mock_person__isnull=False, auth_token__isnull=False)
    # The same people are still the same customers in Mifos, with their first name and phone.
    assert MifosCustomer.objects.get(user=sita).client_id == customers[sita.pk]
    client = MockMifosRecord.objects.get(kind="client", reference=f"user-{sita.pk}")
    assert (client.data["name"], client.data["phone"]) == ("Sita Demo", "+9779790000101")
    assert not OutboxItem.objects.exclude(status="sent").exists()
    assert len(list(private_media.rglob("*.png"))) == photos
    assert Application.objects.get(pk=own.pk).personal
    assert user.auth_token
    assert AuditLog.objects.count() > lines
    assert AuditLog.objects.filter(action="demo.reset").count() == 1


def test_reset_brings_the_first_balance_back(demo, admin_user):
    sita = person("DEMO-B01")
    before = services.balance_of(sita)
    services.set_balance([sita], before + 1, actor=admin_user, about="x")
    assert services.balance_of(sita) == before + 1
    services.reset_demo(actor=admin_user)
    assert services.balance_of(person("DEMO-B01")) == before


def test_reset_needs_mifos(demo, monkeypatch):
    def down(self, date):
        raise integrations.MifosUnavailable("No answer.")

    services.set_failures({"bank": "late"}, actor=None)
    monkeypatch.setattr("integrations.mifos.mock.MockMifos.set_business_date", down)
    with pytest.raises(DomainError):
        services.reset_demo(actor=None)
    assert services.overview()["failing"]


def test_a_taken_number_is_not_stolen(db, monkeypatch):
    first = people.demo_people()[0]
    monkeypatch.setattr(services, "demo_people", lambda: [first])
    get_user_model().objects.create_user(first.phone)
    with pytest.raises(DomainError) as error:
        services.load_demo()
    assert error.value.code == "demo_phone_taken"


def test_tools_are_off_on_a_real_platform(staff_client, settings):
    client = staff_client("Admin")
    settings.DEMO_TOOLS = False
    assert client.get(reverse("portal:demo")).status_code == 403
    assert b"Demo tools" not in client.get(reverse("portal:users")).content
    for action in (services.load_demo, lambda: services.move_clock(actor=None)):
        with pytest.raises(DomainError):
            action()


def test_page(demo, staff_client):
    client = staff_client("Admin")
    page = client.get(reverse("portal:demo"))
    assert b"The calendar" in page.content
    assert b"Kiran Demo" in page.content
    response = client.post(reverse("portal:demo-clock"), {"step": "month"}, follow=True)
    assert b"The date moved by a month." in response.content
    assert b"The demo clock" in response.content
    response = client.post(reverse("portal:demo-failures"), {"bank": "late"}, follow=True)
    assert b"fails on purpose" in response.content
    assert client.get(reverse("portal:demo-reset")).status_code == 200
    assert DemoClock.objects.exists()  # opening the page resets nothing
    response = client.post(reverse("portal:demo-reset"), follow=True)
    assert b"back at the start" in response.content
    assert not DemoClock.objects.exists()


def test_only_an_admin_may_use_the_tools(staff_client):
    client = staff_client("Reviewer", "Finance", "Auditor")
    for name in ("demo-clock", "demo-failures", "demo-reset"):
        assert client.post(reverse(f"portal:{name}")).status_code == 403


def test_nid_numbers_are_personal(demo):
    assert NidDocument.objects.values("nid_number").distinct().count() == len(demo)
