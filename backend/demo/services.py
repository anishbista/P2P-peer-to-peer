"""Demo tools: the demo people, the clock, failures on purpose, and "Reset demo".

Nothing here may run on a real platform: every function that changes something checks `DEMO_TOOLS`.
"""

import json
from datetime import date, timedelta
from decimal import Decimal
from io import BytesIO

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import connection, transaction
from django.db.models import Max
from django.utils import timezone
from PIL import Image, ImageDraw
from rest_framework.authtoken.models import Token

from accounts.models import LoginGuard
from agreements import services as agreements
from cde import services as cde
from complaints import services as complaints
from core.clock import add_months, moved_to, today
from core.exceptions import Conflict, DomainError, NotAllowed
from core.models import DemoClock, DemoJob, IdempotencyRecord
from core.services import record, restore_settings
from integrations import services as integrations
from integrations.models import Consent, MockBalance, MockFailure, MockPayment, MockPerson
from integrations.outside.interface import Service
from integrations.outside.mocks import FAILURES, NO_REPLY, MockBank
from loans.models import Loan
from loans.services import RUNNING
from los import services as los
from market import services as market
from money import services as money
from notify import services as notify
from payment_accounts import services as payment_accounts
from recovery import services as recovery
from registration import services as registration
from registration.exceptions import RegistrationError
from registration.models import (
    Application,
    FaceCheck,
    IncomeDetail,
    NidDocument,
    OtpRequest,
    PersonalDetail,
)
from reports import services as reports

from .people import SEED_FILE, DemoPerson, demo_people

# For signing in to the app as a demo person. No secret: they exist only on test computers.
DEMO_PASSWORD = "demo-himal-2083"

FAILURE_CHOICES = {
    **{
        service.value: (service.label, {NO_REPLY: "No reply"} | failures)
        for service, failures in FAILURES.items()
        if service != Service.WALLET  # nothing uses it yet
    },
    "mifos": ("Mifos (only the mock)", {NO_REPLY: "No reply", "refused": "Refuses every change"}),
}


def _only_in_demo():
    if not settings.DEMO_TOOLS:
        raise NotAllowed("demo_only", "Demo tools are switched off on this platform.")


def _not_while_making():
    """The two accounts take minutes to make. Another tool in between would spoil them. After half
    an hour something is wrong, and the tools work again."""
    since = timezone.now() - timedelta(minutes=30)
    if DemoJob.objects.filter(status=DemoJob.Status.RUNNING, started_at__gt=since).exists():
        text = "The two accounts with data are being made. Wait until they are ready."
        raise Conflict("demo_busy", text)


def _one_at_a_time():
    """Two people pressing at once are handled one after the other. Ends with the transaction."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(2083)")


def overview() -> dict:
    active = dict(MockFailure.objects.values_list("service", "failure"))
    present = MockPerson.objects.filter(user__registration__isnull=False)
    return {
        "today": today(),
        "is_moved": moved_to() is not None,
        "failures": [
            (name, label, choices, active.get(name, ""))
            for name, (label, choices) in FAILURE_CHOICES.items()
        ],
        "failing": bool(active),
        "people": present.count(),
        "stories": present.filter(code__startswith="DEMO-").select_related(
            "user__registration__personal"
        ),
        "password": DEMO_PASSWORD,
    }


# --- Clock ---


def _months_later(day: date, months: int) -> date:
    """The same day of a later month. From the last day of a month to the last day of that one:
    31 January, 28 February and then 28 March would never reach what is due on 31 March."""
    if (day + timedelta(days=1)).day == 1:
        return add_months(day.replace(day=1), months + 1) - timedelta(days=1)
    return add_months(day, months)


def move_clock(*, months: int = 0, actor):
    """The button "Next day" or "Next month"."""
    _only_in_demo()
    _not_while_making()
    move_date(months=months, actor=actor)


def move_date(*, months: int = 0, actor):
    """Move the date by a day, or by `months`, here and in Mifos. Then Mifos closes the day.

    Mifos goes first: if it does not answer, nothing moves and both keep the same date.
    """
    _only_in_demo()
    # Changes of the old day should arrive before it is closed.
    integrations.send_outbox()
    with transaction.atomic():
        _one_at_a_time()
        old = today()
        new = _months_later(old, months) if months else old + timedelta(days=1)
        if new.month != old.month:
            reports.save_month(old)  # before anything of the new month counts
        integrations.set_mifos_date(new)
        DemoClock.objects.update_or_create(pk=1, defaults={"date": new})
        record(actor, "demo.clock", "Demo clock", old=str(old), new=str(new))
        money.daily_work()
        _pay_as_in_their_story()
        recovery.daily_work()  # after that, or people who pay on time would be late
    # So the books of Mifos have the payments of the new day before it closes that day.
    integrations.send_outbox()
    reports.daily_work()
    try:
        integrations.run_mifos_end_of_day()
    except DomainError as error:
        raise DomainError(
            "end_of_day_failed",
            f"The date moved, but the end-of-day job did not finish: {error.message}",
        ) from error


def add_account(user):
    """An invented bank account for a demo person who acts by themselves, if they have none."""
    if payment_accounts.account_of(user) is None:
        payment_accounts.add(user, provider="nabil", number=f"{user.pk:014d}", consent=True)


def _pay_as_in_their_story():
    """Demo borrowers pay what is due by themselves, as "repayment_script" in the seed file says:
    PAYS_ON_TIME, STOPS_AFTER_3 or NONE. Anyone can also pay by hand before that."""
    scripts = {
        row["id"]: row["repayment_script"] for row in json.loads(SEED_FILE.read_text())["borrowers"]
    }
    running = Loan.objects.filter(
        status__in=RUNNING, borrower__mock_person__code__in=scripts, borrower__is_active=True
    )
    for loan in running.select_related("borrower__mock_person", "request"):
        script = scripts[loan.borrower.mock_person.code]
        last = {"PAYS_ON_TIME": loan.term_months, "STOPS_AFTER_3": 3}.get(script, 0)
        for _ in range(last):
            due = money.next_payment(loan)
            if not due or not due.can_pay or due.instalment.due_date > today():
                break
            if due.instalment.number > last:
                break
            try:
                add_account(loan.borrower)
            except DomainError:
                break  # the bank does not answer now
            money.pay_instalment(loan, number=due.instalment.number, actor=loan.borrower)
            money.work()
            loan.refresh_from_db()
            again = money.next_payment(loan)
            if again and again.instalment == due.instalment:
                break  # it failed, or the bank has not answered yet


# --- Balances at the mock bank ---

HIGHEST_BALANCE = Decimal("999999999999.99")  # what the column can hold


def balance_of(user) -> Decimal:
    """What the mock bank has for this person now."""
    return MockBank.balance_without_asking(integrations.bank_account(user))


@transaction.atomic
def set_balance(users, amount: Decimal, *, actor, about: str) -> int:
    """From now on each of these users has `amount` at the mock bank. Only payments look at it: the
    credit check has its own facts. `about` names them in the audit log."""
    _only_in_demo()
    if not 0 <= amount <= HIGHEST_BALANCE or amount != amount.quantize(Decimal("0.01")):
        text = "Enter an amount of 0 or more, with at most two decimals."
        raise DomainError("invalid_input", text, field="amount")
    _one_at_a_time()
    old = str(balance_of(users[0])) if len(users) == 1 else None
    last = MockPayment.objects.aggregate(last=Max("pk"))["last"] or 0
    MockBalance.objects.bulk_create(
        MockBalance(user=user, amount=amount, after_payment=last, set_by=actor.username)
        for user in users
    )
    record(actor, "demo.balance", about, old=old, new=str(amount))
    return len(users)


# --- Failures on purpose ---


@transaction.atomic
def set_failures(chosen: dict[str, str], *, actor):
    """{service: failure}. An empty failure means: work normally."""
    _only_in_demo()
    active = dict(MockFailure.objects.values_list("service", "failure"))
    for service, failure in chosen.items():
        if service not in FAILURE_CHOICES or (
            failure and failure not in FAILURE_CHOICES[service][1]
        ):
            raise DomainError("unknown_failure", "Choose one of the options.")
        old = active.get(service, "")
        if old == failure:
            continue
        if failure:
            MockFailure.objects.update_or_create(service=service, defaults={"failure": failure})
        else:
            MockFailure.objects.filter(service=service).delete()
        record(actor, "demo.failure", service, old=old or None, new=failure or None)


# --- People ---


def _picture(text: str) -> SimpleUploadedFile:
    """A plain card that cannot be mistaken for a real document or face."""
    image = Image.new("RGB", (480, 300), "#DCEEEA")
    ImageDraw.Draw(image).text((40, 110), text, fill="#0B5D57", font_size=36)
    buffer = BytesIO()
    image.save(buffer, "PNG")
    upload = SimpleUploadedFile("demo.png", buffer.getvalue(), "image/png")
    upload.image = Image.open(BytesIO(buffer.getvalue()))  # as the API's ImageField leaves it
    return upload


def _personal(person: DemoPerson) -> dict:
    province, district, municipality = person.place
    return {
        "first_name": person.first_name,
        "last_name": "Demo",
        "date_of_birth": person.born(today()),
        "gender": person.gender,
        "province": province,
        "district": district,
        "municipality": municipality,
        "ward": 1,
    }


def _id_card(person: DemoPerson) -> dict:
    return {
        "nid_number": person.nid_number,
        "full_name": person.full_name,
        "date_of_birth": person.born(today()),
        "gender": person.gender,
        "citizenship_number": person.code,
        "permanent_address": f"{person.place[2]}-1, {person.place[1]}",
        "father_name": "Sample Father",
        "mother_name": "Sample Mother",
    }


def _income(person: DemoPerson) -> dict:
    is_salary = person.source == "salary"
    return {
        "source": person.source,
        "organization": "Demo Company" if is_salary else "",
        "designation": "Staff" if is_salary else "",
        "employment_type": "permanent" if is_salary else "",
        "years_of_service": person.world["income"]["months_in_work"] // 12,
        "monthly_income": Decimal(person.world["income"]["monthly"]),
        "pan": "300000000",
    }


def _users(people: list[DemoPerson]) -> dict:
    """{code: user}, made or put back to the start. Nobody else's account is touched."""
    User = get_user_model()
    known = {
        row.code: row.user
        for row in MockPerson.objects.filter(user__isnull=False).select_related("user")
    }
    owners = dict(
        User.objects.filter(username__in=[p.phone for p in people]).values_list("username", "pk")
    )
    password = make_password(DEMO_PASSWORD)  # slow on purpose, so once for everyone
    users, new = {}, []
    for person in people:
        user = known.get(person.code)
        owner = owners.get(person.phone)
        if owner and (user is None or owner != user.pk):
            raise DomainError(
                "demo_phone_taken",
                f"Another user has the number of {person.code}: {person.phone}.",
            )
        if user is None:
            user = User(username=person.phone)
            new.append(user)
        elif user.username != person.phone:
            user.username = person.phone
            user.save(update_fields=["username"])  # a signal tells Mifos
        # Without an approval there is no password, as for any other user.
        user.password = password if person.passes_id_check else make_password(None)
        user.is_active = True
        users[person.code] = user
    old = [user for user in users.values() if user.pk]
    User.objects.bulk_create(new)
    User.objects.bulk_update(old, ["password", "is_active"])
    return users


@transaction.atomic
def _load(people: list[DemoPerson]):
    """Give each person their user and a finished sign-up, as if staff had approved them.

    Written in bulk, so the audit log does not get lines for each of 319 people.
    """
    users, now = _users(people), timezone.now()
    MockPerson.objects.bulk_create(
        [
            MockPerson(
                code=person.code,
                user=users[person.code],
                nid_number=person.nid_number,
                registered_name=person.registered_name,
                date_of_birth=person.born(today()),
                world=person.world,
            )
            for person in people
        ],
        update_conflicts=True,
        unique_fields=["code"],
        update_fields=["user", "nid_number", "registered_name", "date_of_birth", "world"],
    )
    approved = [person for person in people if person.passes_id_check]
    applications = {
        person.code: Application(
            user=users[person.code],
            status=Application.Status.APPROVED,
            terms_version=settings.TERMS_VERSION,
            terms_accepted_at=now,
            tds_skipped=True,
            submitted_at=now,
            reviewed_at=now,
            biometric_enabled=False,
        )
        for person in approved
    }
    Application.objects.bulk_create(applications.values())

    def picture(person: DemoPerson, title: str):
        """Only people with a story have pictures. The crowd would need 600 files."""
        is_story = person.code.startswith("DEMO-")
        return _picture(f"DEMO {title}\n{person.full_name}") if is_story else ""

    details = [(person, applications[person.code]) for person in approved]
    PersonalDetail.objects.bulk_create(
        [PersonalDetail(application=a, **_personal(p)) for p, a in details]
    )
    NidDocument.objects.bulk_create(
        [
            NidDocument(
                application=a, front_image=picture(p, "ID"), confirmed_at=now, **_id_card(p)
            )
            for p, a in details
        ]
    )
    FaceCheck.objects.bulk_create(
        [FaceCheck(application=a, selfie=picture(p, "FACE"), verified_at=now) for p, a in details]
    )
    IncomeDetail.objects.bulk_create(
        [IncomeDetail(application=a, **_income(p)) for p, a in details]
    )
    Membership = get_user_model().groups.through
    Membership.objects.filter(user__in=users.values()).delete()
    groups = {group.name: group for group in Group.objects.all()}
    Membership.objects.bulk_create(
        [Membership(user=users[p.code], group=groups[p.role.value]) for p in approved]
    )
    for user_id in integrations.users_without_customer([users[p.code].pk for p in approved]):
        integrations.queue_customer(user_id)


def _stop_at_id_check(person: DemoPerson):
    """Take a person through the real sign-up, until the ID check says no."""
    user = MockPerson.objects.get(code=person.code).user
    Application.objects.create(
        user=user, terms_version=settings.TERMS_VERSION, terms_accepted_at=timezone.now()
    )
    registration.save_personal(user, **_personal(person))
    registration.upload_nid(user, front_image=_picture(f"DEMO ID\n{person.full_name}"))
    try:
        registration.confirm_nid(user, consent=True, **_id_card(person))
    except RegistrationError as error:
        if error.code == "nid_mismatch":
            return
        raise
    raise DomainError("demo_broken", f"{person.code} should not pass the ID check.")


@transaction.atomic
def load_demo() -> int:
    """Add the demo people who are missing. Leaves the others alone. Returns how many."""
    _only_in_demo()
    _one_at_a_time()
    if settings.MIFOS_MODE == "mock":
        integrations.setup_mifos()  # the real one is set up by hand, once
    present = set(
        MockPerson.objects.filter(user__registration__isnull=False).values_list("code", flat=True)
    )
    missing = [person for person in demo_people() if person.code not in present]
    _load(missing)
    for person in missing:
        if not person.passes_id_check:
            _stop_at_id_check(person)
    return len(missing)


def borrowers() -> list[tuple[str, cde.Trial]]:
    """(code, trial) of the demo borrowers with a story: who they are and what they ask for."""
    present = {
        row.code: row.user
        for row in MockPerson.objects.filter(user__registration__isnull=False).select_related(
            "user"
        )
    }
    return [
        (
            row["id"],
            cde.Trial(
                name=row["name"],
                user=present[row["id"]],
                amount=Decimal(row["application"]["amount"]),
                term_months=row["application"]["term_months"],
            ),
        )
        for row in json.loads(SEED_FILE.read_text())["borrowers"]
        if row["id"] in present
    ]


# --- Reset ---


def _forget_what_they_did():
    """The one place that deletes records of users, and only those of demo people."""
    users = get_user_model().objects.filter(mock_person__isnull=False)
    phones = [*users.values_list("username", flat=True), *(p.phone for p in demo_people())]
    names = {person.code: person.full_name for person in demo_people()}
    for row in MockPerson.objects.filter(user__registration__personal__isnull=False).select_related(
        "user__registration__personal"
    ):
        if row.user.registration.personal.full_name != names[row.code]:
            integrations.queue_customer_update(row.user_id)  # Mifos gets the old name back
    reports.forget_reports()
    complaints.forget(users)
    recovery.forget_write_offs(users)
    money.forget_money(users)
    payment_accounts.forget(users)
    market.end_loans_with(users)
    agreements.forget_agreements(users)
    market.forget_market(users)
    los.forget_requests(users)
    notify.forget(users)
    cde.forget_decisions(users)
    Application.objects.filter(user__in=users).delete()  # details and photos go with it
    Consent.objects.filter(user__in=users).delete()  # and the checks made with them
    Token.objects.filter(user__in=users).delete()
    IdempotencyRecord.objects.filter(user__in=users).delete()
    IdempotencyRecord.objects.filter(scope="public", body__phone__in=phones).delete()
    OtpRequest.objects.filter(phone__in=phones).delete()
    LoginGuard.objects.filter(username__in=phones).delete()
    MockPayment.objects.all().delete()
    MockBalance.objects.filter(user__in=users).delete()


@transaction.atomic
def reset_demo(*, actor):
    """Everything back to the start, except staff, other users and the audit log."""
    _only_in_demo()
    _not_while_making()
    _one_at_a_time()
    DemoJob.objects.all().delete()
    MockFailure.objects.all().delete()
    # As with moving the clock: without an answer from Mifos, nothing changes.
    integrations.set_mifos_date(None)
    DemoClock.objects.all().delete()
    restore_settings(actor=actor)
    cde.restore_rules(actor=actor)
    _forget_what_they_did()
    integrations.retry_unsent()
    record(actor, "demo.reset", "Demo")
    load_demo()
