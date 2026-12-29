from pathlib import Path

import pytest
from django.apps import apps
from django.conf import settings
from django.contrib import admin
from django.urls import reverse

from agreements.models import Agreement, Signature
from cde.models import Decision, Rule, RuleSet
from complaints.models import Complaint
from core.models import AuditLog, DemoClock, DemoJob, IdempotencyRecord, PlatformSetting
from integrations.models import (
    Consent,
    MifosCustomer,
    MockBalance,
    MockFailure,
    MockMifosRecord,
    MockPayment,
    MockPerson,
    OutboxItem,
    ServiceCall,
)
from loans.models import Instalment, Loan
from los.models import (
    BorrowRequest,
    LendRequest,
    LimitCheck,
    Question,
    RequestDocument,
    StatusChange,
)
from market.models import Listing, Pledge
from money.models import BankMessage, LenderPart, LenderShare, MoneyMove, Repayment
from notify.models import Notification
from payment_accounts.models import PaymentAccount
from recovery.models import LossRecord, WriteOff
from registration import services as registration
from registration.models import Application, NidDocument, OtpRequest
from registration.tests.conftest import TDS, advance, checked_image
from reports.models import DailyCheck, MonthlyFigure

# Every app in this folder, so a new app's models are covered without editing this test.
LOCAL_APPS = [app for app in apps.get_app_configs() if Path(app.path).parent == settings.BASE_DIR]
TODAY = "2026-12-23"
# Models that nobody may change here, each with a way to make one.
MAKE = {
    AuditLog: None,  # the fixtures leave some
    PlatformSetting: None,
    Consent: None,
    ServiceCall: None,
    RuleSet: None,
    Rule: None,
    Decision: lambda user: {
        "user": user,
        "rule_set": RuleSet.objects.get(),
        "made_on": TODAY,
        "amount": 50000,
        "term_months": 12,
        "scenario": "LEGAL_CAP",
        "facts": {},
        "limits": {},
        "rules": [],
        "result": "APPROVE",
        "points": 80,
        "grade": "B",
        "reasons": [],
    },
    BorrowRequest: lambda user: {
        "user": user,
        "amount": 50000,
        "asked_amount": 50000,
        "term_months": 12,
        "purpose": "Books",
        "fee": 1000,
        "asked_on": TODAY,
    },
    LimitCheck: lambda user: {
        "user": user,
        "decision": Decision.objects.create(**MAKE[Decision](user)),
    },
    LendRequest: lambda user: {
        "user": user,
        "amount": 50000,
        "asked_amount": 50000,
        "lowest_grade": "B",
        "longest_term_months": 12,
        "asked_on": TODAY,
    },
    StatusChange: lambda user: {
        "lend_request": LendRequest.objects.create(**MAKE[LendRequest](user)),
        "new": "SUBMITTED",
        "actor": "System",
    },
    Question: lambda user: {
        "lend_request": LendRequest.objects.create(**MAKE[LendRequest](user)),
        "text": "Why?",
        "asked_by_id": 1,
        "asked_by": "reviewer",
        "asked_on": TODAY,
    },
    RequestDocument: lambda user: {
        "question": Question.objects.create(**MAKE[Question](user)),
        "kind": "PDF",
        "file": "requests/x.pdf",
    },
    Listing: lambda user: {
        "request": BorrowRequest.objects.create(**MAKE[BorrowRequest](user)),
        "opened_on": TODAY,
        "open_until": TODAY,
    },
    Pledge: lambda user: {
        "listing": Listing.objects.create(**MAKE[Listing](user)),
        "lend_request": LendRequest.objects.create(**MAKE[LendRequest](user)),
        "lender": user,
        "amount": 1000,
        "pledged_on": TODAY,
    },
    Agreement: lambda user: {
        "request": BorrowRequest.objects.create(**MAKE[BorrowRequest](user)),
        "sign_until": TODAY,
    },
    Signature: lambda user: {
        "agreement": Agreement.objects.create(**MAKE[Agreement](user)),
        "signer": user,
        "number": 0,
    },
    Loan: lambda user: {
        "id": (request := BorrowRequest.objects.create(**MAKE[BorrowRequest](user))).pk,
        "request": request,
        "borrower": user,
        "amount": 50000,
        "rate_pct": 10,
        "term_months": 12,
        "monthly_amount": 4395,
        "paid_out_on": TODAY,
    },
    Instalment: lambda user: {
        "loan": Loan.objects.create(**MAKE[Loan](user)),
        "number": 1,
        "due_date": TODAY,
        "principal": 1,
        "interest": 1,
    },
    PaymentAccount: lambda user: {
        "user": user,
        "provider": "nabil",
        "number": "12345678",
        "holder": "x",
        "added_on": TODAY,
    },
    MoneyMove: lambda user: {
        "request": BorrowRequest.objects.create(**MAKE[BorrowRequest](user)),
        "kind": "FEE",
        "person": user,
        "amount": 1000,
        "status": "DUE",
    },
    BankMessage: lambda user: {
        "service": "bank",
        "key": "k",
        "succeeded": True,
        "amount": 1,
        "outcome": "UNKNOWN",
        "received_on": TODAY,
    },
    LenderShare: lambda user: {
        "loan": Loan.objects.create(**MAKE[Loan](user)),
        "lender": user,
        "pledge": Pledge.objects.create(**MAKE[Pledge](user)),
        "amount": 1000,
    },
    Repayment: lambda user: {
        "loan": Loan.objects.create(**MAKE[Loan](user)),
        "principal": 1,
        "interest": 1,
        "made_on": TODAY,
    },
    LenderPart: lambda user: {
        "share": (share := LenderShare.objects.create(**MAKE[LenderShare](user))),
        "repayment": Repayment.objects.create(
            loan=share.loan, principal=1, interest=1, made_on=TODAY
        ),
        "principal": 1,
        "interest": 1,
    },
    WriteOff: lambda user: {
        "loan": Loan.objects.create(**MAKE[Loan](user)),
        "reason": "x",
        "amount": 1,
        "days_late": 91,
        "asked_by": user,
        "asked_on": TODAY,
    },
    LossRecord: lambda user: {
        "share": (share := LenderShare.objects.create(**MAKE[LenderShare](user))),
        "write_off": WriteOff.objects.create(
            loan=share.loan, reason="x", amount=1, days_late=91, asked_on=TODAY
        ),
        "amount": 1,
    },
    DailyCheck: lambda user: {
        "checked_on": TODAY,
        "actor": "System",
        "result": "GOOD",
        "loans": 0,
    },
    MonthlyFigure: lambda user: {
        "month": "2026-12-01",
        "as_of": TODAY,
        **dict.fromkeys(["loans", "running", "late_loans"], 0),
        **dict.fromkeys(["defaulted_loans", "written_off_loans"], 0),
        **dict.fromkeys(["lent", "still_out", "late_out", "lost"], 0),
    },
    Complaint: lambda user: {
        "user": user,
        "topic": "OTHER",
        "text": "x",
        "sent_on": TODAY,
        "due_on": TODAY,
    },
    Notification: lambda user: {"user": user, "code": "borrow_question", "sent_on": TODAY},
    IdempotencyRecord: lambda user: {"scope": "public", "key": "k" * 16},
    DemoClock: lambda user: {"date": TODAY},
    DemoJob: lambda user: {"asked_by": user},
    OutboxItem: lambda user: {"key": "k", "action": "escrow.deposit", "payload": {}},
    MifosCustomer: lambda user: {"user": user, "mode": "mock", "client_id": 5},
    MockMifosRecord: lambda user: {"kind": "client", "reference": "k"},
    MockPerson: lambda user: {"code": "k", "user": user, "date_of_birth": TODAY, "world": {}},
    MockFailure: lambda user: {"service": "bank", "failure": "late"},
    MockBalance: lambda user: {"user": user, "amount": 1, "after_payment": 0, "set_by": "x"},
    MockPayment: lambda user: {
        "service": "bank",
        "key": "k",
        "amount": 1,
        "succeeded": True,
        "message_on": TODAY,
        "copies": 1,
    },
}
READ_ONLY = list(MAKE)
MODELS = [model for app in LOCAL_APPS for model in app.get_models()]


def url(model, page, *args):
    return reverse(f"admin:{model._meta.app_label}_{model._meta.model_name}_{page}", args=args)


@pytest.fixture
def full_user(user):
    advance(user, "tds")
    registration.upload_tds(user, image=checked_image())
    registration.confirm_tds(user, **TDS)
    registration.submit(user, declaration_accepted=True)
    return user


def test_every_model_is_registered():
    assert Application in MODELS
    assert [model for model in MODELS if model not in admin.site._registry] == []


@pytest.mark.parametrize("model", MODELS, ids=lambda model: model.__name__)
def test_pages_open(admin_client, full_user, model):
    assert admin_client.get(url(model, "changelist"), {"q": "98"}).status_code == 200
    assert admin_client.get(url(model, "add")).status_code == (
        403 if model in [OtpRequest, *READ_ONLY] else 200
    )
    if record := model.objects.first():
        page = admin_client.get(url(model, "change", record.pk))
        assert page.status_code == 200
        assert b"code_hash" not in page.content


@pytest.mark.parametrize("model", READ_ONLY, ids=lambda model: model.__name__)
def test_read_only_records(admin_client, full_user, model):
    if make := MAKE[model]:
        model.objects.create(**make(full_user))
    record = model.objects.first()
    assert admin_client.post(url(model, "change", record.pk), {"note": "x"}).status_code == 403
    assert admin_client.post(url(model, "delete", record.pk), {"post": "yes"}).status_code == 403


def test_status_cannot_be_changed_here(admin_client, full_user):
    application = Application.objects.get()
    page = url(Application, "change", application.pk)
    data = {"user": full_user.pk, "status": "approved", "biometric_enabled": "unknown"}
    admin_client.post(page, data)
    application.refresh_from_db()
    assert application.status == "submitted"


def test_edits_use_the_same_checks(admin_client, full_user):
    nid = NidDocument.objects.get()
    page = url(NidDocument, "change", nid.pk)
    form = admin_client.get(page).context["adminform"].form
    data = {name: form[name].value() or "" for name in form.fields if name != "confirmed_at"}
    data |= {"full_name": "Gita Rai", "date_of_birth": "1995-05-01"}
    assert b"at least 18" in admin_client.post(page, data | {"date_of_birth": "2020-01-01"}).content
    assert admin_client.post(page, data).status_code == 302
    nid.refresh_from_db()
    assert nid.full_name == "Gita Rai"
    assert nid.front_image


def test_deleting_here_removes_photos(
    admin_client, full_user, private_media, django_capture_on_commit_callbacks
):
    assert len(list(private_media.rglob("*.png"))) == 3
    page = url(Application, "delete", Application.objects.get().pk)
    with django_capture_on_commit_callbacks(execute=True):
        assert admin_client.post(page, {"post": "yes"}).status_code == 302
    assert not list(private_media.rglob("*.png"))


def test_login_is_limited_here_too(client, admin_user):
    for _ in range(5):
        client.post(reverse("admin:login"), {"username": "admin", "password": "wrong"})
    response = client.post(reverse("admin:login"), {"username": "admin", "password": "password"})
    assert b"Too many wrong attempts" in response.content
