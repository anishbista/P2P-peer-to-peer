from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from core.exceptions import DomainError
from integrations.models import Consent, ServiceCall
from registration import providers, services
from registration.models import OtpRequest

from .conftest import INCOME, NID, PERSONAL, TDS, advance, checked_image


def raises(code):
    return pytest.raises(DomainError, check=lambda error: error.code == code)


@pytest.mark.parametrize("raw", ["9812345678", "+977 981-2345678", "9779812345678"])
def test_normalize_phone(raw):
    assert services.normalize_phone(raw) == "+9779812345678"


@pytest.mark.parametrize("raw", ["", "981234567", "9612345678", "98123456789", "९८१२३४५६७८"])
def test_normalize_phone_rejects(raw):
    with raises("invalid_phone"):
        services.normalize_phone(raw)


def test_otp_needs_terms(db):
    with raises("terms_required"):
        services.request_otp(phone="9812345678", terms_accepted=False)


def test_otp_resend_cooldown(db):
    services.request_otp(phone="9812345678", terms_accepted=True)
    with raises("otp_too_soon"):
        services.request_otp(phone="9812345678", terms_accepted=True)


def test_otp_locks_after_five_wrong_attempts(db):
    services.request_otp(phone="9812345678", terms_accepted=True)
    for _ in range(5):
        with raises("otp_invalid"):
            services.verify_otp(phone="9812345678", code="000000")
    with raises("otp_locked"):
        services.verify_otp(phone="9812345678", code="123456")


def test_otp_expires_and_is_single_use(db):
    services.request_otp(phone="9812345678", terms_accepted=True)
    services.verify_otp(phone="9812345678", code="123456")
    with raises("otp_expired"):
        services.verify_otp(phone="9812345678", code="123456")
    OtpRequest.objects.update(consumed_at=None, expires_at=timezone.now() - timedelta(seconds=1))
    with raises("otp_expired"):
        services.verify_otp(phone="9812345678", code="123456")


def test_mocks_are_refused_when_disabled(db, settings):
    settings.REGISTRATION_USE_MOCKS = False
    with raises("provider_unavailable"):
        services.request_otp(phone="9812345678", terms_accepted=True)


def test_returning_user_resumes(user):
    advance(user, "face")
    OtpRequest.objects.update(created_at=timezone.now() - timedelta(minutes=2))
    services.request_otp(phone="9812345678", terms_accepted=True)
    _, application = services.verify_otp(phone="9812345678", code="123456")
    assert application.user == user
    assert services.current_step(application) == "face"


def test_full_flow(user):
    advance(user, "tds")
    services.upload_tds(user, image=checked_image("JPEG"))
    assert services.current_step(services.get_application(user)) == "tds"
    services.confirm_tds(user, **TDS)
    application = services.submit(user, declaration_accepted=True)
    assert application.status == "submitted"
    application = services.set_biometric(user, enabled=True)
    assert services.current_step(application) == "done"


def test_steps_must_be_in_order(user):
    with raises("step_out_of_order"):
        services.save_income(user, **INCOME)


def test_under_age_is_rejected(user):
    today = timezone.localdate()
    tomorrow_18 = (today + timedelta(days=1)).replace(year=today.year - 18)
    with raises("under_age"):
        services.save_personal(user, **PERSONAL | {"date_of_birth": tomorrow_18})


def test_nid_is_prefilled_from_extraction(user):
    advance(user, "nid_confirm")
    nid = services.get_application(user).nid
    assert nid.full_name == "Sita Rai"
    assert nid.confirmed_at is None


def test_new_nid_needs_confirmation_and_face_again_and_removes_old_files(
    user, private_media, django_capture_on_commit_callbacks
):
    advance(user, "tds")
    with django_capture_on_commit_callbacks(execute=True):
        application = services.upload_nid(user, front_image=checked_image())
    done = services.completed_steps(application)
    assert not done["nid_confirm"] and not done["face"]
    assert done["income"]
    assert len(list(private_media.rglob("*.png"))) == 1


def test_editing_an_earlier_step_keeps_later_ones(user):
    advance(user, "review")
    application = services.save_personal(user, **PERSONAL | {"first_name": "Gita"})
    assert services.current_step(application) == "review"


def test_image_rules(user, monkeypatch):
    advance(user, "face")
    with raises("image_type"):
        services.verify_face(user, selfie=checked_image("GIF"))
    monkeypatch.setattr(services, "MAX_IMAGE_BYTES", 1)
    with raises("image_too_large"):
        services.verify_face(user, selfie=checked_image())


def test_failed_liveness(user, monkeypatch):
    advance(user, "face")
    monkeypatch.setattr(providers, "check_liveness", lambda *args: False)
    with raises("face_not_verified"):
        services.verify_face(user, selfie=checked_image())


def test_income_rules(user):
    advance(user, "income")
    with raises("employment_required"):
        services.save_income(user, **INCOME | {"organization": ""})
    with raises("invalid_pan"):
        services.save_income(user, **INCOME | {"pan": "123"})
    with raises("invalid_amount"):
        services.save_income(user, **INCOME | {"monthly_income": Decimal(-1)})
    services.save_income(user, source="agriculture", monthly_income=Decimal(20000))


def test_tds_rules(user):
    advance(user, "tds")
    with raises("step_out_of_order"):
        services.confirm_tds(user, **TDS)
    services.upload_tds(user, image=checked_image())
    with raises("tax_exceeds_income"):
        services.confirm_tds(user, **TDS | {"tax_deducted": Decimal("960000.01")})


def test_skipping_tds_removes_an_uploaded_certificate(user):
    advance(user, "tds")
    services.upload_tds(user, image=checked_image())
    application = services.skip_tds(user)
    assert not hasattr(application, "tds")
    assert services.current_step(application) == "review"


def test_submit_needs_declaration_and_locks_editing(user):
    advance(user, "review")
    with raises("declaration_required"):
        services.submit(user, declaration_accepted=False)
    services.submit(user, declaration_accepted=True)
    with raises("already_submitted"):
        services.confirm_nid(user, consent=True, **NID)


@pytest.mark.parametrize(
    ("today", "expected"),
    [(date(2026, 12, 22), "2082/83"), (date(2026, 7, 1), "2081/82")],
)
def test_last_fiscal_year(today, expected):
    assert providers.last_fiscal_year(today) == expected


# --- National ID check ---


def confirm(user, **changes):
    return services.confirm_nid(user, **{"consent": True, **NID, **changes})


def test_id_check_needs_consent(user):
    advance(user, "nid_confirm")
    with raises("consent_required"):
        confirm(user, consent=False)
    assert not Consent.objects.exists()
    confirm(user)
    consent = Consent.objects.get()
    assert (consent.user, consent.service) == (user, "national_id")
    assert "identity" in consent.purpose
    assert ServiceCall.objects.get(consent=consent).outcome == "match"


@pytest.mark.parametrize(
    ("failure", "code"),
    [
        ("mismatch", "nid_mismatch"),
        ("not_found", "nid_not_found"),
        ("already_used", "nid_used"),
        ("no_reply", "provider_unavailable"),
    ],
)
def test_failed_id_check_stops_the_user_and_stays_on_record(user, fail, failure, code):
    advance(user, "nid_confirm")
    fail("national_id", failure)
    with raises(code):
        confirm(user)
    assert services.current_step(services.get_application(user)) == "nid_confirm"
    assert ServiceCall.objects.get().outcome == failure
    fail("national_id", "")
    confirm(user)  # corrected, so they can go on


def test_one_id_card_for_one_account(user):
    advance(user, "face")
    services.request_otp(phone="9712345678", terms_accepted=True)
    _, second = services.verify_otp(phone="9712345678", code="123456")
    advance(second.user, "nid_confirm")
    assert services.get_application(second.user).nid.nid_number != NID["nid_number"]
    with raises("nid_used"):
        confirm(second.user)
    confirm(second.user, nid_number="999-999-999-9")


@pytest.mark.parametrize(
    ("failure", "code"), [("wrong_code", "otp_invalid"), ("expired_code", "otp_expired")]
)
def test_sms_code_can_fail_on_purpose(db, fail, failure, code):
    fail("sms", failure)
    services.request_otp(phone="9812345678", terms_accepted=True)
    with raises(code):
        services.verify_otp(phone="9812345678", code="123456")
