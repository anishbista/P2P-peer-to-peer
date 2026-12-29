"""Two accounts that show everything: loans of every kind, paid and late, on both sides.

One click asks for it. The helper program (`send_outbox --watch`) then plays seven months, which
takes minutes with the real Mifos: too long for a web page. Everything goes through the same
functions as the app and the portal, so no rule is skipped. It works only in the demo.
"""

import logging
import time
from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from complaints import services as complaints
from core.clock import today
from core.exceptions import Conflict, DomainError
from core.models import STAFF_ROLES, DemoJob, Role
from core.services import record, set_roles
from integrations import services as integrations
from integrations.models import MockFailure
from loans.models import Loan
from los import services as los
from los.models import BorrowRequest, LendRequest
from market import services as market
from market.models import Listing
from money import services as money
from money.models import MoneyMove
from recovery import services as recovery
from registration import services as registration
from reports import services as reports

from .helpers import Agreement, _person, _send, _sign
from .services import _only_in_demo, _picture, add_account, move_date, set_balance

log = logging.getLogger(__name__)
D = Decimal
Job = DemoJob.Status

# Nobody of the demo script is among them, so both can be shown.
FIRST, SECOND = "CROWD-B177", "CROWD-B165"  # Bishal and Niraj
OTHERS = {
    "stops": "CROWD-B040",
    "short": "CROWD-B120",
    "calm": "CROWD-B044",
    "funding": "CROWD-B168",
    "listed": "CROWD-B033",
    "empty": "CROWD-B116",
    "no_history": "CROWD-B012",
}
LARGE_LENDER = "CROWD-L002"
LENDERS = [f"CROWD-L{number:03d}" for number in (3, 4, 5, 6, 7, 8, 9, 11, 12, 14)]
CAST = [FIRST, SECOND, *OTHERS.values(), LARGE_LENDER, *LENDERS]
# Signs for staff where a second person is needed. Nobody can log in with it.
STAFF_NAME = "demo-helper"
# Numbers for the new user who waits for approval. The next one, when the last was approved.
NEW_USERS = [f"97900090{number:02d}" for number in range(1, 100)]
MONTHS = 7


# --- Asking for it, and what the page shows ---


def _check_clean():
    if MockFailure.objects.exists():
        text = 'A service fails on purpose. Set everything to "Works normally" first.'
        raise Conflict("demo_failing", text)
    users = [_person(code) for code in CAST]
    asked = [kind.objects.filter(user__in=users).exists() for kind in (BorrowRequest, LendRequest)]
    if any(asked):
        text = "These people have loans or requests already. Reset the demo first."
        raise Conflict("demo_not_clean", text)


@transaction.atomic
def ask(*, actor) -> DemoJob:
    _only_in_demo()
    get_user_model().objects.select_for_update().get(pk=actor.pk)  # two quick clicks: one job
    if DemoJob.objects.filter(status__in=[Job.WAITING, Job.RUNNING]).exists():
        raise Conflict("demo_busy", "The two accounts are being made already.")
    _check_clean()
    record(actor, "demo.showcase", "Two accounts with data")
    return DemoJob.objects.create(asked_by=actor)


def overview() -> dict:
    accounts = []
    for code in (FIRST, SECOND):
        try:
            user = _person(code)
        except DomainError:
            continue
        accounts.append((user.registration, user.username.removeprefix("+977")))
    return {"job": DemoJob.objects.first(), "accounts": accounts}


# --- The helper program does it ---


def end_stopped():
    """When the helper program starts, nobody can be in the middle of it any more."""
    text = "The helper program stopped halfway. Reset the demo and try again."
    DemoJob.objects.filter(status=Job.RUNNING).update(
        status=Job.FAILED, problem=text, ended_at=timezone.now()
    )


def work():
    """Make the accounts if someone asked for them. Never raises: the program must go on."""
    with transaction.atomic():
        waiting = DemoJob.objects.select_for_update(skip_locked=True).filter(status=Job.WAITING)
        job = waiting.first()
        if job is None:
            return
        job.status, job.started_at = Job.RUNNING, timezone.now()
        job.save()
    try:
        _check_clean()
        _Story(job.asked_by).play()
    except DomainError as error:
        job.status, job.problem = Job.FAILED, error.message[:300]
    except Exception:
        log.exception("The two accounts could not be made")
        job.status = Job.FAILED
        job.problem = "Something went wrong. The messages of the helper program say what."
    else:
        job.status = Job.DONE
    job.ended_at = timezone.now()
    job.save()


def _helper():
    user, is_new = get_user_model().objects.get_or_create(
        username=STAFF_NAME, defaults={"is_staff": True, "is_active": False}
    )
    if is_new:
        user.set_unusable_password()
        user.save()
        set_roles(user, [role for role in STAFF_ROLES if role != Role.AUDITOR], actor=None)
    return user


def _expect(found, wanted, what: str):
    if found != wanted:
        raise Conflict("demo_stuck", f"{what}: {found} instead of {wanted}. Reset the demo.")


class _Story:
    def __init__(self, actor):
        self.actor, self.helper = actor, _helper()
        self.first, self.second = _person(FIRST), _person(SECOND)
        self.people = {name: _person(code) for name, code in OTHERS.items()}
        self.lenders = [_person(code) for code in LENDERS]

    def play(self):
        both = [Role.BORROWER, Role.LENDER]
        for user in (self.first, self.second):
            set_roles(user, both, actor=self.actor)
        users = [self.first, self.second, *self.people.values(), *self.lenders]
        set_balance(users, D(600_000), actor=self.actor, about="People of the two accounts")
        self._past()
        self._loss()
        self._now()
        self._for_staff()
        self._books()
        reports.run_check(actor=self.actor)

    # Single steps

    def _books(self):
        money.work()
        integrations.send_outbox()
        money.daily_work()

    def _ask(self, user, amount, months, purpose, wanted="LISTED") -> BorrowRequest:
        request = los.ask_to_borrow(
            user, amount=D(amount), term_months=months, purpose=purpose, consent=True
        )
        if request.status == "IN_REVIEW" and wanted == "LISTED":
            request = los.approve(
                request, amount=D(amount), reason="Looked at by hand", actor=self.helper
            )
        _expect(request.status, wanted, "A borrow request")
        return request

    def _pledge(self, lender, request, most=None) -> bool:
        if not market.open_lend_requests(lender):
            plan = los.ask_to_lend(
                lender,
                amount=D(300_000),
                lowest_grade="NEW",
                longest_term_months=36,
                consent=True,
            )
            _expect(plan.status, "OPEN", "A lend request")
        listing = Listing.objects.get(request=request)
        offer = market.offer_for(lender, listing)
        if offer.problem:
            return False
        amount = min(offer.highest, D(most or offer.highest))
        market.pledge(lender, listing, amount=amount, accepts_risk=True)
        request.refresh_from_db()
        return True

    def _fill(self, request, parts):
        """First these amounts, then the other lenders until it is full."""
        for lender, amount in parts:
            _expect(self._pledge(lender, request, amount), True, "A pledge")
        for lender in self.lenders:
            if request.status != "LISTED":
                break
            self._pledge(lender, request)
        _expect(request.status, "SIGNING", "A full loan")
        return request

    def _lenders_of(self, request):
        listing = Listing.objects.get(request=request)
        return [pledge.lender for pledge in market.active_pledges(listing)]

    def _lenders_sign(self, request):
        for user in self._lenders_of(request):
            _sign(user, Agreement.objects.get(request=request))

    def _fund(self, request, waits_for=None):
        self._lenders_sign(request)
        _sign(request.user, Agreement.objects.get(request=request))
        add_account(request.user)
        money.send(MoneyMove.objects.get(request=request, kind="FEE"), actor=request.user)
        money.work()
        for lender in self._lenders_of(request):
            if lender != waits_for:
                _send(lender, request)
        self._books()
        request.refresh_from_db()

    def _loan(self, user, amount, months, purpose, *parts) -> Loan:
        request = self._fill(self._ask(user, amount, months, purpose), parts)
        self._fund(request)
        _expect(request.status, "PAID_OUT", "A payout")
        for _ in range(40):  # the instalments come from Mifos
            loan = Loan.objects.filter(pk=request.pk).first()
            if loan and loan.instalments.count() == months:
                return loan
            time.sleep(3)
            self._books()
        raise Conflict("demo_stuck", "Mifos did not make the instalments. Reset the demo.")

    def _pay(self, loan) -> bool:
        """The next instalment. False when it is too early for it."""
        loan.refresh_from_db()
        due = money.next_payment(loan)
        if due is None:
            return True
        if not due.can_pay:
            return False
        money.pay_instalment(loan, number=due.instalment.number, actor=loan.borrower)
        self._books()
        return True

    def _move(self, months: int = 0):
        try:
            move_date(months=months, actor=self.actor)
        except DomainError as error:
            if error.code != "end_of_day_failed":  # the next one closes that day too
                raise

    # The parts of the story

    def _past(self):
        one, two, people = self.first, self.second, self.people
        lenders = self.lenders
        closed = self._loan(one, 30_000, 3, "Education", (two, 10_000), (lenders[0], 20_000))
        main = self._loan(one, 180_000, 12, "Business", (two, 15_000))
        self.late = self._loan(two, 100_000, 12, "Farming", (one, 25_000))
        self.lost = self._loan(people["stops"], 60_000, 12, "Vehicle", (one, 25_000), (two, 20_000))
        short = self._loan(
            people["short"], 25_000, 3, "Medical treatment", (one, 15_000), (two, 10_000)
        )
        calm = self._loan(people["calm"], 80_000, 24, "Home repair", (one, 25_000), (two, 25_000))
        self._move()
        for month in range(1, MONTHS + 1):
            paying = [closed, main, short, calm]
            paying += [self.lost] if month <= 3 else []
            paying += [self.late] if month < MONTHS else []
            early = [loan for loan in paying if not self._pay(loan)]
            if early:
                self._move()
                for loan in early:
                    self._pay(loan)
            self._move(months=1)

    def _loss(self):
        for _ in range(6):
            self.lost.refresh_from_db()
            self.late.refresh_from_db()
            if (self.lost.status, self.late.status) == ("DEFAULTED", "LATE"):
                break
            self._move()
        _expect((self.lost.status, self.late.status), ("DEFAULTED", "LATE"), "The late loans")
        asked = recovery.ask_write_off(
            self.lost, reason="No payment for three months", actor=self.actor
        )
        recovery.approve_write_off(asked.pk, amount=asked.amount, actor=self.helper)
        self._books()

    def _now(self):
        one, two, people = self.first, self.second, self.people
        # Everyone else has signed.
        self._lenders_sign(self._fill(self._ask(one, 40_000, 6, "Shop stock"), [(two, 10_000)]))
        # Only the share of the first account is missing.
        request = self._ask(people["funding"], 50_000, 12, "Household goods")
        self._fund(self._fill(request, [(one, 20_000), (two, 10_000)]), waits_for=one)
        _expect(request.status, "FUNDING", "The loan that waits for a share")
        # Two loans to find: one with promises, one without.
        request = self._ask(people["listed"], 100_000, 12, "Business")
        for lender, amount in [(one, 10_000), (self.lenders[1], 25_000), (self.lenders[2], 25_000)]:
            self._pledge(lender, request, amount)
        self._ask(people["empty"], 75_000, 24, "Education")
        # The second account: a question from staff, and a "no" because of the late payment.
        plan = self._large_plan(two, 400_000)
        text = "Where does this money come from? A short answer is enough."
        los.ask_question(plan, text=text, actor=self.helper)
        self._ask(two, 50_000, 12, "Vehicle", wanted="DECLINED")
        answered = complaints.send(
            one, topic="PAYMENT", text="I paid this month, but I did not get a message."
        )
        text = "Your payment arrived the same day. The message is in the app now."
        complaints.answer(answered, text=text, actor=self.helper)
        complaints.send(two, topic="LOAN", text="Can I pay the late instalment in two parts?")
        for user in (one, two):
            los.check_my_limit(user, consent=True)

    def _large_plan(self, user, amount) -> LendRequest:
        plan = los.ask_to_lend(
            user, amount=D(amount), lowest_grade="B", longest_term_months=24, consent=True
        )
        _expect(plan.status, "IN_REVIEW", "A large lend request")
        return plan

    def _for_staff(self):
        self._ask(self.people["no_history"], 40_000, 12, "Education", wanted="IN_REVIEW")
        self._large_plan(_person(LARGE_LENDER), 500_000)
        self._new_user()

    def _new_user(self):
        """Someone who has finished the sign-up. They are nobody of the demo people, so they stay
        after a reset, and the next time only a new one is made if they were approved."""
        User = get_user_model()
        for number in NEW_USERS:
            user = User.objects.filter(username=f"+977{number}").first()
            if user is None:
                break
            if registration.get_application(user).status == "submitted":
                return
        else:
            return
        registration.request_otp(phone=number, terms_accepted=True)
        _, application = registration.verify_otp(phone=number, code="123456")
        user, name = application.user, "Nisha Demo"
        same = {"date_of_birth": date(today().year - 30, 4, 12), "gender": "female"}
        registration.save_personal(
            user,
            first_name="Nisha",
            middle_name="",
            last_name="Demo",
            email="",
            province="bagmati",
            district="Lalitpur",
            municipality="Lalitpur",
            ward=5,
            **same,
        )
        registration.upload_nid(user, front_image=_picture(f"DEMO ID\n{name}"))
        registration.confirm_nid(
            user,
            consent=True,
            nid_number=registration.get_application(user).nid.nid_number,
            full_name=name,
            full_name_ne="",
            citizenship_number="DEMO-NEW",
            permanent_address="Lalitpur-5",
            father_name="Sample Father",
            mother_name="Sample Mother",
            **same,
        )
        registration.verify_face(user, selfie=_picture(f"DEMO FACE\n{name}"))
        registration.save_income(
            user,
            source="salary",
            organization="Demo Company",
            designation="Staff",
            employment_type="permanent",
            years_of_service=3,
            monthly_income=D(55_000),
            other_income=None,
            pan="300000001",
        )
        registration.skip_tds(user)
        registration.submit(user, declaration_accepted=True)
