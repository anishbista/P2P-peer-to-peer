"""Stand-ins for the outside services. The same person always gets the same answers.

A demo person's answers are in `MockPerson`. Anyone else's are worked out from their phone
number. Staff can make each service fail on purpose (`MockFailure`).
"""

import random
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Sum

from core.clock import today

from ..models import MockBalance, MockFailure, MockPayment, MockPerson
from .interface import (
    Bank,
    BankReport,
    BureauReport,
    CreditBureau,
    IdResult,
    IncomeCheck,
    IncomeReport,
    NationalId,
    PaymentMessage,
    PaymentService,
    Person,
    SentCode,
    Service,
    ServiceUnavailable,
    Sms,
    Wallet,
)

CODE = "123456"
WRONG_CODE = "000000"
NO_REPLY = "no_reply"

# What staff can switch on, for each service. "No reply" is there for all of them.
FAILURES = {
    Service.NATIONAL_ID: {
        "mismatch": "Name or birth date does not match",
        "not_found": "Not found",
        "already_used": "Already used",
    },
    Service.BUREAU: {"no_history": "No credit history", "blacklisted": "Blacklisted"},
    Service.INCOME: {"not_confirmed": "Income not confirmed"},
    Service.BANK: {
        "failed": "Transfer fails",
        "late": "Message comes a day late",
        "twice": "Same message twice",
        "not_theirs": "Account is in another name",
    },
    Service.WALLET: {"failed": "Payment cancelled", "twice": "Paid message comes twice"},
    Service.SMS: {"wrong_code": "The code is refused", "expired_code": "The code has expired"},
}


def invent_world(rng: random.Random) -> dict:
    """What the outside services know about a made-up person. Same shape as seed/demo_people.json."""
    has_history = rng.random() > 0.15
    income = rng.randrange(18, 151) * 1000
    return {
        "bureau": {
            "score": rng.randint(420, 880) if has_history else None,
            "months_history": rng.randint(3, 96) if has_history else 0,
            "is_blacklisted": rng.random() < 0.04,
            "days_late_now": rng.choice([0] * 9 + [35]) if has_history else None,
            "inquiries_90d": rng.choice([0, 0, 1, 1, 2, 3, 6]),
            "active_loans": rng.choice([0, 0, 1, 1, 2, 3]) if has_history else 0,
            "on_time_pct_12m": rng.randint(75, 100) if has_history else None,
            "existing_instalments": rng.randrange(0, income // 5000 + 1) * 1000
            if has_history
            else 0,
        },
        "income": {
            "monthly": income,
            "is_verified": rng.random() > 0.05,
            "months_in_work": rng.randint(2, 120),
        },
        "bank": {
            "name_match_pct": rng.choice([100] * 9 + [80]),
            "average_balance": rng.randrange(2, 121) * 1000,
            "positive_months_6m": rng.randint(2, 6),
        },
        "device": {"other_accounts": 0 if rng.random() > 0.03 else 1},
    }


def invent_id_number(rng: random.Random) -> str:
    digits = f"{rng.randrange(10**9, 10**10)}"
    return f"{digits[:3]}-{digits[3:6]}-{digits[6:9]}-{digits[9]}"


class Mock:
    service: Service

    def __init__(self):
        self.failure = active_failure(self.service)
        if self.failure == NO_REPLY:
            raise ServiceUnavailable()

    @staticmethod
    def _demo_person(person: Person) -> MockPerson | None:
        return MockPerson.objects.filter(user_id=person.user_id).first()

    def _world(self, person: Person) -> dict:
        known = self._demo_person(person)
        return known.world if known else invent_world(random.Random(person.phone))


def active_failure(service: str) -> str:
    row = MockFailure.objects.filter(service=service).first()
    return row.failure if row else ""


class MockNationalId(Mock, NationalId):
    service = Service.NATIONAL_ID

    def read_number(self, person: Person) -> str:
        known = self._demo_person(person)
        return known.nid_number if known else invent_id_number(random.Random(person.phone))

    def check(self, person: Person, *, number: str, full_name: str, date_of_birth: date):
        if self.failure:
            return IdResult(self.failure)
        known = self._demo_person(person)
        if known is None:
            return IdResult.MATCH
        if number != known.nid_number:
            return IdResult.NOT_FOUND
        same_name = full_name.split() == known.registered_name.split()
        same_date = date_of_birth == known.date_of_birth
        return IdResult.MATCH if same_name and same_date else IdResult.MISMATCH


class MockBureau(Mock, CreditBureau):
    service = Service.BUREAU

    def report(self, person: Person) -> BureauReport:
        facts = self._world(person)["bureau"]
        if self.failure == "no_history":
            facts |= {"score": None, "months_history": 0, "active_loans": 0}
            facts |= {"days_late_now": None, "on_time_pct_12m": None, "existing_instalments": 0}
        if self.failure == "blacklisted":
            facts |= {"is_blacklisted": True}
        return BureauReport(
            **facts | {"existing_instalments": Decimal(facts["existing_instalments"])}
        )


class MockIncome(Mock, IncomeCheck):
    service = Service.INCOME

    def report(self, person: Person) -> IncomeReport:
        facts = self._world(person)["income"]
        if self.failure == "not_confirmed":
            facts |= {"is_verified": False}
        return IncomeReport(**facts | {"monthly": Decimal(facts["monthly"])})


class MockPayments(Mock, PaymentService):
    def _has_money(self, payer: str, amount: Decimal) -> bool:
        return True

    def pay(self, *, key: str, payer: str, payee: str, amount: Decimal) -> None:
        failed = self.failure == "failed" or not self._has_money(payer, amount)
        MockPayment.objects.get_or_create(
            service=self.service,
            key=key,
            defaults={
                "payer": payer,
                "payee": payee,
                "amount": amount,
                "succeeded": not failed,
                "message_on": today() + timedelta(days=self.failure == "late"),
                "copies": 2 if self.failure == "twice" else 1,
            },
        )

    def messages(self) -> list[PaymentMessage]:
        due = MockPayment.objects.select_for_update(skip_locked=True).filter(
            service=self.service, message_on__lte=today(), copies__gt=0
        )
        messages, told = [], []
        for payment in due.order_by("pk"):
            message = PaymentMessage(payment.key, payment.succeeded, payment.amount)
            messages += [message] * payment.copies
            told.append(payment.pk)
        MockPayment.objects.filter(pk__in=told).update(copies=0)
        return messages


def _total(payments) -> Decimal:
    return payments.aggregate(total=Sum("amount"))["total"] or Decimal(0)


class MockBank(MockPayments, Bank):
    service = Service.BANK

    def report(self, person: Person) -> BankReport:
        facts = self._world(person)["bank"]
        return BankReport(
            name_match_pct=facts["name_match_pct"],
            average_balance=Decimal(facts["average_balance"]),
            positive_months_6m=facts["positive_months_6m"],
        )

    def owns(self, person: Person, *, provider: str, number: str, holder: str) -> bool:
        return self.failure != "not_theirs"

    def _has_money(self, payer: str, amount: Decimal) -> bool:
        return self.balance(payer) >= amount

    @classmethod
    def balance_without_asking(cls, account: str) -> Decimal:
        """For staff: also while the bank "does not answer" on purpose."""
        bank = cls.__new__(cls)
        bank.failure = ""
        return bank.balance(account)

    def balance(self, account: str) -> Decimal:
        """`user-12`, or one of our own accounts, which start empty."""
        start, moves = 0, MockPayment.objects.filter(service=self.service, succeeded=True)
        if account.startswith("user-"):
            user_id = int(account.removeprefix("user-"))
            chosen = MockBalance.objects.filter(user_id=user_id).first()
            if chosen:
                start, moves = chosen.amount, moves.filter(pk__gt=chosen.after_payment)
            else:
                start = self._opening_balance(user_id)
        return start + _total(moves.filter(payee=account)) - _total(moves.filter(payer=account))

    def _opening_balance(self, user_id: int) -> int:
        from django.contrib.auth import get_user_model

        phone = get_user_model().objects.get(pk=user_id).username
        bank = self._world(Person(user_id, phone))["bank"]
        return bank.get("balance", bank["average_balance"])


class MockWallet(MockPayments, Wallet):
    service = Service.WALLET


class MockSms(Mock, Sms):
    service = Service.SMS

    def send_code(self, phone: str, lifetime: timedelta) -> SentCode:
        return SentCode(
            code=WRONG_CODE if self.failure == "wrong_code" else CODE,
            lifetime=timedelta(0) if self.failure == "expired_code" else lifetime,
        )


MOCKS = {
    mock.service: mock
    for mock in [MockNationalId, MockBureau, MockIncome, MockBank, MockWallet, MockSms]
}
