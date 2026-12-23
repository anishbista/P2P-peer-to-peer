"""A stand-in for Mifos that needs nothing running.

The only code outside Mifos that may calculate a schedule. It remembers its records in our
database, because the web pages and the outbox sender are separate programs.
"""

from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal

from django.conf import settings
from django.db import transaction

from core.clock import today

from .interface import (
    CURRENCY,
    ESCROW_ACCOUNTS,
    ESCROW_DEPOSIT,
    ESCROW_PRODUCT_NAME,
    ESCROW_WITHDRAWAL,
    LOAN_PRODUCT,
    LOAN_PRODUCT_NAME,
    PRODUCT_TERMS,
    TRUSTEE,
    TRUSTEE_NAME,
    Instalment,
    MifosClient,
    MifosRefused,
    MifosStatus,
    MifosUnavailable,
    ProductTerms,
    Schedule,
    SetupItem,
)

PAISA = Decimal("0.01")


def _round(value: Decimal) -> Decimal:
    return value.quantize(PAISA, ROUND_HALF_EVEN)


def add_months(start: date, months: int) -> date:
    """The same day of a later month, or its last day when that month is shorter."""
    year, month = divmod(start.month - 1 + months, 12)
    first = date(start.year + year, month + 1, 1)
    following = date(first.year + first.month // 12, first.month % 12 + 1, 1)
    return first.replace(day=min(start.day, (following - first).days))


class MockMifos(MifosClient):
    def __init__(self):
        from ..models import MockMifosRecord

        self.records = MockMifosRecord.objects

    def _fail_on_purpose(self):
        if settings.MIFOS_MOCK_FAILURE == "no_reply":
            raise MifosUnavailable("The mock Mifos is set to not reply.")

    def status(self) -> MifosStatus:
        self._fail_on_purpose()
        return MifosStatus(version="mock", business_date=today())

    @transaction.atomic
    def setup(self, terms: ProductTerms) -> list[SetupItem]:
        self._fail_on_purpose()
        items = [
            ("currency", CURRENCY, f"Currency {CURRENCY}"),
            ("loan_product", LOAN_PRODUCT, f"Loan product {LOAN_PRODUCT_NAME}"),
            ("savings_product", ESCROW_PRODUCT_NAME, f"Savings product {ESCROW_PRODUCT_NAME}"),
            ("client", TRUSTEE, f"Client {TRUSTEE_NAME}"),
            *[("savings_account", name, f"Account {name}") for name in ESCROW_ACCOUNTS],
        ]
        done = []
        for kind, reference, label in items:
            _, created = self.records.get_or_create(kind=kind, reference=reference)
            done.append(SetupItem(label, created))
        self._save_terms(vars(terms))
        return done

    def preview_schedule(
        self, *, amount: Decimal, rate_pct: Decimal, months: int, start: date
    ) -> Schedule:
        self._fail_on_purpose()
        rate = rate_pct / 1200  # a month, counting 30 days of a 360-day year
        monthly = _round(amount * rate / (1 - (1 + rate) ** -months) if rate else amount / months)
        balance, instalments = amount, []
        for number in range(1, months + 1):
            interest = _round(balance * rate)
            principal = balance if number == months else monthly - interest
            balance -= principal
            instalments.append(
                Instalment(number, add_months(start, number), principal, interest, balance)
            )
        return Schedule(instalments)

    def apply(self, action: str, payload: dict, *, key: str) -> dict:
        """Like the real one, it repeats its first answer to a key, even when that was a no."""
        self._fail_on_purpose()
        old = self.records.filter(kind="command", reference=key).first()
        data = old.data if old else self._do(action, payload, key)
        if "refused" in data:
            raise MifosRefused(data["refused"], replayed=bool(old))
        return data["result"]

    @transaction.atomic
    def _do(self, action: str, payload: dict, key: str) -> dict:
        problem = self._problem(action, payload)
        if action == PRODUCT_TERMS and not problem:
            self._save_terms(payload)
        answer = {"refused": problem} if problem else {"result": {"mock": True}}
        data = {"action": action, "payload": payload, **answer}
        self.records.create(kind="command", reference=key, data=data)
        return data

    def _problem(self, action: str, payload: dict) -> str:
        if settings.MIFOS_MOCK_FAILURE == "refused":
            return "The mock Mifos is set to refuse."
        if action == PRODUCT_TERMS:
            return ""
        account = payload["account"]
        if not self.records.filter(kind="savings_account", reference=account).exists():
            return f"The account {account} does not exist. Run setup_mifos first."
        if action == ESCROW_WITHDRAWAL and Decimal(payload["amount"]) > self.balance(account):
            return "Not enough money in the account."
        return ""

    def balance(self, account: str) -> Decimal:
        moves = self.records.filter(
            kind="command", data__payload__account=account, data__has_key="result"
        )
        signs = {ESCROW_DEPOSIT: 1, ESCROW_WITHDRAWAL: -1}
        return sum(
            (signs[m.data["action"]] * Decimal(m.data["payload"]["amount"]) for m in moves),
            Decimal(0),
        )

    def _save_terms(self, terms: dict):
        self.records.filter(kind="loan_product", reference=LOAN_PRODUCT).update(data=terms)
