"""What our code may ask of each outside service. `mocks.py` offers exactly this, and a live
version of a service must do the same."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from django.db import models

from core.exceptions import DomainError


class Service(models.TextChoices):
    NATIONAL_ID = "national_id", "National ID"
    BUREAU = "bureau", "Credit bureau"
    INCOME = "income", "Income check"
    BANK = "bank", "Bank and escrow"
    WALLET = "wallet", "Wallet"
    SMS = "sms", "SMS codes"


class ServiceUnavailable(DomainError):
    """No answer. For a payment: repeat it with the same key."""

    status_code = 503

    def __init__(self, message: str = "The service does not answer. Try again later."):
        super().__init__("provider_unavailable", message)


@dataclass(frozen=True)
class Person:
    """Whom a check is about."""

    user_id: int
    phone: str


class IdResult(models.TextChoices):
    MATCH = "match", "Matches"
    MISMATCH = "mismatch", "Does not match"
    NOT_FOUND = "not_found", "Not found"
    ALREADY_USED = "already_used", "Already used"


@dataclass(frozen=True)
class BureauReport:
    score: int | None  # None: no credit history
    months_history: int
    is_blacklisted: bool
    days_late_now: int | None
    inquiries_90d: int
    active_loans: int
    on_time_pct_12m: int | None
    existing_instalments: Decimal


@dataclass(frozen=True)
class IncomeReport:
    monthly: Decimal
    is_verified: bool
    months_in_work: int


@dataclass(frozen=True)
class BankReport:
    name_match_pct: int
    average_balance: Decimal
    positive_months_6m: int


@dataclass(frozen=True)
class SentCode:
    code: str
    lifetime: timedelta


@dataclass(frozen=True)
class PaymentMessage:
    """What the bank or wallet tells us afterwards. The same one can come twice."""

    key: str
    succeeded: bool
    amount: Decimal


class NationalId(ABC):
    @abstractmethod
    def read_number(self, person: Person) -> str:
        """The number on the person's card (a part of reading its photo)."""

    @abstractmethod
    def check(
        self, person: Person, *, number: str, full_name: str, date_of_birth: date
    ) -> IdResult: ...


class CreditBureau(ABC):
    @abstractmethod
    def report(self, person: Person) -> BureauReport: ...


class IncomeCheck(ABC):
    @abstractmethod
    def report(self, person: Person) -> IncomeReport: ...


class PaymentService(ABC):
    @abstractmethod
    def pay(self, *, key: str, payer: str, payee: str, amount: Decimal) -> None:
        """Ask for a payment. The result comes later as a message. A repeated key does nothing."""

    @abstractmethod
    def messages(self) -> list[PaymentMessage]:
        """New messages. Each is handed out once, unless the service itself repeats it."""


class Bank(PaymentService):
    @abstractmethod
    def report(self, person: Person) -> BankReport: ...

    @abstractmethod
    def owns(self, person: Person, *, provider: str, number: str, holder: str) -> bool:
        """Is there such an account, and is it in the name of `holder`?"""


class Wallet(PaymentService):
    pass


class Sms(ABC):
    @abstractmethod
    def send_code(self, phone: str, lifetime: timedelta) -> SentCode: ...
