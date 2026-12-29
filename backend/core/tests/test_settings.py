import json
from datetime import date
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from core import services
from core.exceptions import DomainError
from core.models import AuditLog, DemoClock, PlatformSetting

PAGE = reverse("portal:settings")
API = reverse("api-settings")


@pytest.fixture
def admin(db):
    return get_user_model().objects.create_superuser("boss", password="x")


def form_data(client, **changes):
    form = client.get(PAGE).context["form"]
    return {name: form[name].value() for name in form.fields} | changes


def test_seed_file_is_loaded_completely(db):
    seed = json.loads(services.SEED_FILE.read_text(), parse_float=Decimal)
    now = services.platform_settings()
    expected = seed["base"] | seed["scenarios"]["LEGAL_CAP"]
    expected["scenario_label"] = expected.pop("label")
    assert now.pop("active_scenario") == "LEGAL_CAP"
    assert now == expected


def test_loading_again_keeps_changed_values(admin):
    services.update_settings({("", "min_pledge"): "2000"}, actor=admin)
    services.load_settings()
    assert services.platform_settings()["min_pledge"] == 2000


def test_change_on_the_web_reaches_the_api_and_the_audit_log(admin, client):
    client.force_login(admin)
    assert client.get(API).json()["lender_cap_per_borrower"] == "25000.00"
    response = client.post(PAGE, form_data(client, lender_cap_per_borrower="30000"))
    assert response.status_code == 302
    assert client.get(API).json()["lender_cap_per_borrower"] == "30000.00"

    entry = AuditLog.objects.get()  # only the one real change
    assert (entry.actor, entry.target) == ("boss", "lender_cap_per_borrower")
    assert (entry.old_value, entry.new_value) == ("25000.00", "30000.00")
    assert b"30000.00" in client.get(reverse("portal:audit")).content


def test_api_hides_how_decisions_are_scored(client, db):
    assert not {"approve_at_points", "min_bureau_score", "rate_by_grade"} & set(
        client.get(API).json()
    )


@pytest.mark.parametrize(
    ("scenario", "key", "value"),
    [
        ("", "min_pledge", "abc"),
        ("", "min_pledge", "NaN"),
        ("", "min_pledge", "0"),
        ("", "min_pledge", "10.005"),
        ("", "min_pledge", "25001"),  # above lender_cap_per_borrower
        ("", "min_term_months", "3.5"),
        ("", "min_term_months", "37"),
        ("", "escrow_max_days", "2"),
        ("", "max_active_rules", "26"),
        ("", "platform_fee_pct", "101"),
        ("", "borrow_approval_mode", "NEVER"),
        ("", "currency", "INR"),
        ("", "active_scenario", "CAP_LIFTED"),
        ("LEGAL_CAP", "max_rate_pct", "10.01"),
        ("LEGAL_CAP", "rate_by_grade.A", "10.5"),
        ("CAP_LIFTED", "rate_by_grade.C", "15.5"),
    ],
)
def test_bad_values_change_nothing(admin, scenario, key, value):
    before = services.platform_settings()
    with pytest.raises(DomainError):
        services.update_settings({("", "listing_days"): "9", (scenario, key): value}, actor=admin)
    assert services.platform_settings() == before
    assert not AuditLog.objects.exists()


def test_page_shows_the_error_beside_the_field(admin, client):
    client.force_login(admin)
    response = client.post(PAGE, form_data(client, escrow_max_days="2"))
    assert response.context["form"].errors["escrow_max_days"] == ["Must be at most 1."]


def test_switching_the_scenario(admin, client):
    client.force_login(admin)
    pages = [reverse("core:home"), PAGE, reverse("portal:login"), reverse("admin:index")]
    for page in pages:
        content = client.get(page).content.decode()
        assert '<p class="demo-strip">Demo</p>' in content, page

    client.post(reverse("portal:scenario"), {"scenario": "CAP_LIFTED"})
    now = client.get(API).json()
    assert (now["active_scenario"], now["max_rate_pct"]) == ("CAP_LIFTED", "15.00")
    for page in pages:
        assert "Demo · Scenario: cap lifted" in client.get(page).content.decode(), page
    assert AuditLog.objects.get().action == "scenario.switched"

    client.post(reverse("portal:scenario"), {"scenario": "NOPE"})
    assert PlatformSetting.objects.get(key="active_scenario").value == "CAP_LIFTED"


def test_the_app_gets_the_date_of_the_platform(client, db):
    DemoClock.objects.update_or_create(pk=1, defaults={"date": date(2027, 10, 24)})
    assert client.get(API).json()["today"] == "2027-10-24"
