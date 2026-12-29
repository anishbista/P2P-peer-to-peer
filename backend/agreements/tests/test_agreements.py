"""Step 9: the agreement and its signatures."""

import hashlib
import re
from datetime import timedelta
from decimal import Decimal
from threading import Barrier, Thread

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import DatabaseError, connection, transaction
from django.utils import timezone

from agreements import pdf, services
from agreements.models import Agreement, Signature
from core.clock import today
from core.exceptions import DomainError
from core.models import AuditLog, DemoClock
from core.services import switch_scenario, update_settings
from demo import services as demo_tools
from integrations import services as integrations
from los import services as los
from los.models import BorrowRequest, LendRequest
from los.tests.conftest import App
from market.models import Listing, Pledge
from notify.models import Notification
from registration.models import OtpRequest

from .conftest import ask_code, read, sign


def code(response):
    return response.status_code, response.json()["code"]


def messages(user):
    return list(Notification.objects.filter(user=user).values_list("code", flat=True))


def page_of(agreement):
    request = agreement.request
    schedule = integrations.preview_schedule(
        amount=request.amount, rate_pct=request.rate_pct, months=request.term_months
    )
    return pdf.page(services.terms_of(agreement, schedule))


# --- "Done when" ---


def test_the_shares_add_up_to_the_loan(full, app):
    _, _, agreement = full(app)
    page = page_of(agreement)
    shares = re.findall(r'<td class="n share">NPR ([\d,.]+)</td>', page)
    amounts = [Decimal(share.replace(",", "")) for share in shares]
    assert amounts == [Decimal("25000.00")] * 8
    assert sum(amounts) == agreement.request.amount == 200000


def test_shares_that_do_not_add_up_make_no_agreement(full, app, monkeypatch):
    _, _, agreement = full(app)
    agreement.request.amount = Decimal("200000.01")
    with pytest.raises(ValueError, match="do not add up"):
        page_of(agreement)


def test_one_changed_letter_is_noticed(full, app):
    sita, lenders, agreement = full(app)
    assert sign(sita, agreement).status_code == 200
    agreement.refresh_from_db()
    path = agreement.file.path
    with open(path, "rb") as file:
        good = file.read()
    assert services.is_intact(agreement)
    with open(path, "wb") as file:
        file.write(good.replace(b"%PDF-1", b"%PDF-2", 1))
    assert not services.is_intact(agreement)
    assert read(lenders[0], agreement)["problem"]["code"] == "agreement_changed"
    assert code(ask_code(lenders[0], agreement)) == (409, "agreement_changed")
    assert lenders[0].get(f"agreements/{agreement.pk}/file/").status_code == 409
    with open(path, "wb") as file:
        file.write(good)
    assert services.is_intact(agreement)


def test_funding_waits_for_every_signature(full, app):
    sita, lenders, agreement = full(app)
    for number, sender in enumerate([sita, *lenders[:7]], start=1):
        assert sign(sender, agreement).json()["stage"] == "SIGNING", number
    request = BorrowRequest.objects.get()
    with pytest.raises(DomainError) as error:
        los.move(request, "FUNDING")
    assert error.value.code == "signatures_missing"
    assert BorrowRequest.objects.get().status == "SIGNING"
    assert sign(lenders[7], agreement).json()["stage"] == "FUNDING"
    assert messages(sita.user)[0] == "borrow_signed"
    assert messages(lenders[0].user)[0] == "pledge_signed"


def test_funding_also_checks_the_file(full, app):
    sita, lenders, agreement = full(app)
    for sender in [sita, *lenders]:
        sign(sender, agreement)
    request = BorrowRequest.objects.get()
    BorrowRequest.objects.update(status="SIGNING")
    with open(Agreement.objects.get().file.path, "ab") as file:
        file.write(b" ")
    with pytest.raises(DomainError) as error:
        los.move(request, "FUNDING")
    assert error.value.code == "agreement_changed"


# --- The file ---


def test_the_file(full, app):
    sita, lenders, agreement = full(app)
    mine = read(sita, agreement)
    response = sita.get(f"agreements/{agreement.pk}/file/")
    assert response["Content-Type"] == "application/pdf"
    assert "no-store" in response["Cache-Control"]
    assert response.content.startswith(b"%PDF-")
    assert hashlib.sha256(response.content).hexdigest() == mine["fingerprint"]
    # Everyone gets the very same file, and it is made only once.
    assert lenders[3].get(f"agreements/{agreement.pk}/file/").content == response.content
    assert read(lenders[3], agreement)["fingerprint"] == mine["fingerprint"]


def test_what_the_page_says(full, app):
    sita, lenders, agreement = full(app)
    page = page_of(agreement)
    for text in (
        "Sample, not reviewed by a lawyer",
        "नमुना, वकिलले नजाँचेको",
        "NPR 200,000.00",
        "NPR 4,000.00",  # fee
        "17,583.18",
        "The lenders carry the loss",
        "घाटा ऋणदाताले बेहोर्छन्",
        "If the borrower does not pay",
        "Lender 8",
        "ऋणदाता ८",
        "BS)",
        "२०८",
    ):
        assert text in page, text
    assert page.count("<td>12</td>") == 1  # twelve payments
    for word in ("guaranteed", "assured", "safe return"):
        assert word not in page.lower()
    people = [sita.user, *(sender.user for sender in lenders)]
    for user in people:
        assert user.username[-10:] not in page
        assert user.registration.personal.full_name not in page
        assert user.registration.nid.nid_number not in page
    names = [sender.user.registration.personal.first_name for sender in lenders]
    assert [name for name in names if name in page] == []


def test_the_borrowers_words_cannot_load_or_run_anything(full, app, private_media):
    secret = private_media / "secret.css"
    secret.write_text("body { color: red }")
    _, _, agreement = full(app)
    agreement.request.purpose = f'<link rel="stylesheet" href="{secret.as_uri()}">'
    page = page_of(agreement)
    assert "<link" not in page
    assert "&lt;link" in page


def test_only_signers_see_an_agreement(full, app):
    _, _, agreement = full(app)
    maya = app("DEMO-B06")
    for path in ("", "file/"):
        assert maya.get(f"agreements/{agreement.pk}/{path}").status_code == 404
    for path in ("code/", "sign/"):
        data = {"code": "123456", "fingerprint": "0" * 64, "has_read": True}
        assert maya.post(f"agreements/{agreement.pk}/{path}", data).status_code == 404


def test_lenders_are_numbers_for_each_other(full, app):
    sita, lenders, agreement = full(app)
    mine = read(lenders[2], agreement)
    assert (mine["my_number"], mine["first_name"]) == (3, "Sita")
    assert [s["number"] for s in mine["signers"]] == list(range(9))
    assert [s["number"] for s in mine["signers"] if s["is_me"]] == [3]
    assert mine["signers"][0]["amount"] is None
    assert "Demo" not in str(mine)
    # Both find it from what they already have.
    assert sita.get("borrow-requests/").json()["results"][0]["agreement"] == str(agreement.pk)
    assert lenders[2].get("pledges/").json()["results"][0]["agreement"] == str(agreement.pk)


def test_mifos_down_when_the_loan_gets_full(full, app, fail):
    # The last pledge still counts, and the file comes later.
    fail("mifos", "")
    sita, _, agreement = full(app)
    fail("mifos", "no_reply")
    answer = read(sita, agreement)
    assert (answer["is_ready"], answer["can_sign"]) == (False, False)
    assert answer["problem"]["code"] == "agreement_not_ready"
    assert code(ask_code(sita, agreement)) == (409, "agreement_not_ready")
    fail("mifos", "")
    answer = read(sita, agreement)
    assert (answer["is_ready"], answer["can_sign"]) == (True, True)


@pytest.mark.django_db(transaction=True)
def test_the_file_is_made_right_after_the_last_pledge(full, app):
    _, _, agreement = full(app)
    assert agreement.fingerprint
    assert services.is_intact(agreement)


# --- Signing ---


def test_what_a_signature_holds(full, app):
    sita, _, agreement = full(app)
    answer = sign(sita, agreement).json()
    assert (answer["signed_on"], answer["can_sign"]) == (str(today()), False)
    signature = Signature.objects.get(signer=sita.user)
    assert signature.signed_at
    assert signature.fingerprint == answer["fingerprint"]
    line = AuditLog.objects.filter(action="agreement.signed").get()
    assert (line.actor, line.new_value) == (f"App user {sita.user.pk}", answer["fingerprint"])
    # The answer got lost and the app sends it again.
    data = {"code": "123456", "fingerprint": answer["fingerprint"], "has_read": True}
    again = sita.post(f"agreements/{agreement.pk}/sign/", data)
    assert again.json() == answer
    assert AuditLog.objects.filter(action="agreement.signed").count() == 1
    assert code(ask_code(sita, agreement)) == (409, "already_signed")


@pytest.mark.parametrize(
    ("changes", "error"),
    [
        ({"code": "654321"}, (400, "otp_invalid")),
        ({"code": "12345"}, (400, "invalid_input")),
        ({"has_read": False}, (400, "agreement_not_read")),
        ({"fingerprint": "0" * 64}, (409, "agreement_changed")),
    ],
)
def test_refused(full, app, changes, error):
    sita, _, agreement = full(app)
    assert code(sign(sita, agreement, **changes)) == error
    assert not Signature.objects.exclude(signed_at=None).exists()


def test_wrong_codes_are_counted(full, app):
    sita, _, agreement = full(app)
    assert code(sign(sita, agreement, code="111111")) == (400, "otp_invalid")
    data = {"fingerprint": read(sita, agreement)["fingerprint"], "has_read": True}
    path = f"agreements/{agreement.pk}/sign/"
    for _ in range(4):
        assert code(sita.post(path, data | {"code": "111111"})) == (400, "otp_invalid")
    assert code(sita.post(path, data | {"code": "123456"})) == (429, "otp_locked")


@pytest.mark.parametrize(
    ("failure", "error"), [("wrong_code", "otp_invalid"), ("expired_code", "otp_expired")]
)
def test_the_sms_service_can_fail(full, app, fail, failure, error):
    sita, _, agreement = full(app)
    fail("sms", failure)
    assert code(sign(sita, agreement)) == (400, error)


def test_asking_again_after_leaving_the_page_uses_the_same_code(full, app):
    """The app forgets that it asked when the page closes. It must still show where to type it."""
    sita, _, agreement = full(app)
    OtpRequest.objects.all().delete()
    assert ask_code(sita, agreement).status_code == 200
    data = {"fingerprint": read(sita, agreement)["fingerprint"], "has_read": True}
    path = f"agreements/{agreement.pk}/sign/"
    assert code(sita.post(path, data | {"code": "111111"})) == (400, "otp_invalid")

    assert ask_code(sita, agreement).status_code == 200
    sent = OtpRequest.objects.get()  # no second SMS
    assert sent.attempts == 1  # and wrong tries are not forgotten
    assert sita.post(path, data | {"code": "123456"}).status_code == 200


def test_asking_again_still_waits_when_the_code_no_longer_works(full, app):
    sita, _, agreement = full(app)
    for change in (
        {"attempts": 5},
        {"expires_at": timezone.now()},
        {"consumed_at": timezone.now()},
    ):
        OtpRequest.objects.all().delete()
        assert ask_code(sita, agreement).status_code == 200
        OtpRequest.objects.update(**change)
        assert code(ask_code(sita, agreement)) == (429, "otp_too_soon")


def test_a_code_to_log_in_does_not_hold_up_signing(full, app):
    sita, _, agreement = full(app)
    OtpRequest.objects.all().delete()
    login = {"phone": sita.user.username, "terms_accepted": True}
    assert sita.post("registration/otp/request/", login).status_code == 200
    assert ask_code(sita, agreement).status_code == 200
    # The same kind still waits.
    assert code(sita.post("registration/otp/request/", login)) == (429, "otp_too_soon")
    assert OtpRequest.objects.count() == 2


def test_codes_for_signing_and_for_login_are_apart(full, app):
    sita, _, agreement = full(app)
    phone = sita.user.username
    answer = read(sita, agreement)
    data = {"code": "123456", "fingerprint": answer["fingerprint"], "has_read": True}
    path = f"agreements/{agreement.pk}/sign/"
    login = {"phone": phone, "terms_accepted": True}
    assert sita.post("registration/otp/request/", login).status_code == 200
    assert code(sita.post(path, data)) == (400, "otp_expired")  # no signing code was sent

    OtpRequest.objects.all().delete()
    ask_code(sita, agreement)
    verify = sita.post("registration/otp/verify/", {"phone": phone, "code": "123456"})
    assert code(verify) == (400, "otp_expired")
    assert sita.post(path, data).status_code == 200


def test_a_rate_above_the_cap_cannot_be_signed(listed, lender, app):
    from .conftest import pledge

    switch_scenario("CAP_LIFTED", actor=None)
    listing = listed("DEMO-B02", amount="25000")  # 13%
    prakash = lender()
    pledge(prakash, listing)
    agreement = Agreement.objects.get()
    assert read(prakash, agreement)["can_sign"] is True
    switch_scenario("LEGAL_CAP", actor=None)
    assert code(ask_code(prakash, agreement)) == (409, "rate_not_allowed")


@pytest.mark.django_db(transaction=True)
def test_the_last_two_sign_at_the_same_moment(listed, lender, app):
    from .conftest import pledge

    listing = listed("DEMO-B06", amount="25000")
    prakash, maya = lender(), app("DEMO-B06")
    pledge(prakash, listing)
    agreement, start, answers = Agreement.objects.get(), Barrier(2), []
    for sender in (maya, prakash):
        ask_code(sender, agreement)

    def send(user, name):
        sender = App(user, name)
        data = {"code": "123456", "fingerprint": agreement.fingerprint, "has_read": True}
        start.wait()
        try:
            answers.append(sender.post(f"agreements/{agreement.pk}/sign/", data).status_code)
        finally:
            connection.close()

    people = [(maya.user, "DEMO-B06"), (prakash.user, "DEMO-L01")]
    threads = [Thread(target=send, args=person) for person in people]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert answers == [200, 200]
    assert BorrowRequest.objects.get().status == "FUNDING"
    assert messages(maya.user).count("borrow_signed") == 1


# --- Reminders and time ---


def test_reminders_then_expiry(full, app):
    sita, lenders, agreement = full(app)
    sign(sita, agreement)
    assert agreement.sign_until == today() + timedelta(days=3)
    prakash = lenders[0]
    first = messages(prakash.user)
    services.daily_work()
    assert messages(prakash.user) == first  # not on the first day
    for day in range(1, 4):
        demo_tools.move_clock(actor=None)
        services.daily_work()  # a second look on the same day sends nothing
        assert messages(prakash.user).count("pledge_sign") == day
    reminder = prakash.get("notifications/").json()["results"][0]
    assert str(agreement.sign_until) in reminder["text"]
    assert "borrow_sign" not in messages(sita.user)  # she has signed

    demo_tools.move_clock(actor=None)
    assert BorrowRequest.objects.get().status == "EXPIRED"
    assert set(Pledge.objects.values_list("status", flat=True)) == {"RETURNED"}
    assert LendRequest.objects.get(user=prakash.user).status == "OPEN"
    assert messages(sita.user)[0] == "borrow_unsigned"
    assert messages(prakash.user)[0] == "pledge_returned"
    assert code(ask_code(prakash, agreement)) == (409, "signing_closed")


def test_reading_messages_brings_reminders(full, app):
    _, lenders, agreement = full(app)
    read(lenders[0], agreement)
    DemoClock.objects.create(date=today() + timedelta(days=1))
    codes = [m["code"] for m in lenders[1].get("notifications/").json()["results"]]
    assert codes[0] == "pledge_sign"


def test_the_days_come_from_the_settings(full, app):
    update_settings({("", "signing_days"): "5"}, actor=None)
    _, _, agreement = full(app)
    assert agreement.sign_until == today() + timedelta(days=5)


def test_the_borrower_can_cancel_until_everyone_signed(full, app):
    sita, lenders, agreement = full(app)
    sign(lenders[0], agreement)
    assert sita.post(f"borrow-requests/{agreement.request_id}/cancel/").status_code == 200
    assert code(ask_code(lenders[1], agreement)) == (409, "signing_closed")


# --- Records ---


def test_nothing_can_be_changed_afterwards(full, app):
    sita, _, agreement = full(app)
    sign(sita, agreement)
    signed = Signature.objects.filter(signer=sita.user)
    for action in (
        lambda: Agreement.objects.update(fingerprint="0" * 64),
        lambda: signed.update(signed_at=None),
        lambda: Signature.objects.filter(signed_at=None).update(number=99),
        lambda: Signature.objects.all().delete(),
        lambda: Agreement.objects.all()._raw_delete("default"),
    ):
        with pytest.raises(DatabaseError), transaction.atomic():
            action()


@pytest.mark.parametrize("everyone", [False, True])
def test_reset_demo(full, app, private_media, django_capture_on_commit_callbacks, everyone):
    sita, lenders, agreement = full(app)
    for sender in [sita, *lenders] if everyone else [sita]:
        sign(sender, agreement)
    assert list(private_media.rglob("agreements/*.pdf"))
    with django_capture_on_commit_callbacks(execute=True):
        demo_tools.reset_demo(actor=None)
    for model in (Signature, Agreement, Pledge, Listing, BorrowRequest, LendRequest):
        assert not model.objects.exists()
    assert not list(private_media.rglob("agreements/*.pdf"))


@pytest.mark.parametrize("everyone", [False, True])
def test_reset_with_a_borrower_who_is_no_demo_person(full, app, everyone):
    """Sita stands for someone who signed up herself."""
    from market import services as market

    sita, lenders, agreement = full(app)
    for sender in [sita, *lenders] if everyone else [sita]:
        sign(sender, agreement)
    others = get_user_model().objects.filter(mock_person__isnull=False).exclude(pk=sita.user.pk)
    market.end_loans_with(others)
    services.forget_agreements(others)
    market.forget_market(others)
    assert BorrowRequest.objects.get().status == ("REFUNDED" if everyone else "EXPIRED")
    assert not Agreement.objects.exists()
    assert Listing.objects.exists()


def test_the_watch_loop_sends_reminders(full, app, monkeypatch):
    _, lenders, agreement = full(app)
    read(lenders[0], agreement)
    DemoClock.objects.create(date=today() + timedelta(days=1))

    def stop(seconds):
        raise KeyboardInterrupt

    monkeypatch.setattr("integrations.management.commands.send_outbox.time.sleep", stop)
    monkeypatch.setattr(
        "integrations.management.commands.send_outbox.close_old_connections", lambda: None
    )
    call_command("send_outbox", "--watch")
    assert messages(lenders[1].user)[0] == "pledge_sign"
