"""A stand-in for Mifos that needs nothing running.

The only code outside Mifos that may calculate a schedule. It remembers its records in our
database, because the web pages and the outbox sender are separate programs.
"""

from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal

from django.db import transaction
from django.utils import timezone

from core.clock import add_months

from .interface import (
    CURRENCY,
    CUSTOMER_CLOSE,
    CUSTOMER_CREATE,
    CUSTOMER_UPDATE,
    DELETED_NAME,
    ESCROW_ACCOUNTS,
    ESCROW_DEPOSIT,
    ESCROW_PRODUCT_NAME,
    ESCROW_WITHDRAWAL,
    LOAN_ACTIONS,
    LOAN_APPROVE,
    LOAN_CREATE,
    LOAN_PRODUCT,
    LOAN_PRODUCT_NAME,
    PREVIEW_PRODUCT,
    PREVIEW_PRODUCT_NAME,
    PRODUCT_TERMS,
    TRUSTEE,
    TRUSTEE_NAME,
    Instalment,
    MifosClient,
    MifosLoan,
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


class MockMifos(MifosClient):
    def __init__(self):
        from ..models import MockFailure, MockMifosRecord

        self.records = MockMifosRecord.objects
        row = MockFailure.objects.filter(service="mifos").first()
        self.failure = row.failure if row else ""

    def _fail_on_purpose(self):
        if self.failure == "no_reply":
            raise MifosUnavailable("The mock Mifos is set to not reply.")

    def status(self) -> MifosStatus:
        self._fail_on_purpose()
        saved = self.records.filter(kind="date").first()
        moved = saved and saved.data["business_date"]
        return MifosStatus("mock", date.fromisoformat(moved) if moved else timezone.localdate())

    def set_business_date(self, date: date | None) -> None:
        self._fail_on_purpose()
        self.records.update_or_create(
            kind="date", reference="business", defaults={"data": {"business_date": date}}
        )

    def run_end_of_day(self) -> None:
        self._fail_on_purpose()
        self.records.create(
            kind="end_of_day",
            reference=str(self.records.filter(kind="end_of_day").count() + 1),
            data={"business_date": self.status().business_date},
        )

    @transaction.atomic
    def setup(self, terms: ProductTerms) -> list[SetupItem]:
        self._fail_on_purpose()
        items = [
            ("currency", CURRENCY, f"Currency {CURRENCY}"),
            ("loan_product", LOAN_PRODUCT, f"Loan product {LOAN_PRODUCT_NAME}"),
            ("preview_product", PREVIEW_PRODUCT, f"Loan product {PREVIEW_PRODUCT_NAME}"),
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
        result = {"mock": True}
        if action == PRODUCT_TERMS and not problem:
            self._save_terms(payload)
        if action in LOAN_ACTIONS:
            if not problem:
                result |= self._loan(action, payload)
        elif "customer" in payload and not problem:
            result |= self._customer(action, payload)
        answer = {"refused": problem} if problem else {"result": result}
        kept = {"action": action, "payload": payload, **answer}
        if "phone" in payload or action == CUSTOMER_CLOSE:  # not kept a second time
            kept["payload"] = {"customer": payload["customer"]}
            if problem and "phone" in payload:
                kept["refused"] = problem.replace(payload["phone"], "(phone)")
        self.records.create(kind="command", reference=key, data=kept)
        return answer

    def _problem(self, action: str, payload: dict) -> str:
        if self.failure == "refused":
            return "The mock Mifos is set to refuse."
        if action == PRODUCT_TERMS:
            return ""
        if action in LOAN_ACTIONS:
            return self._loan_problem(action, payload)
        if "customer" in payload:
            return self._customer_problem(action, payload)
        account = payload["account"]
        if not self.records.filter(kind="savings_account", reference=account).exists():
            return f"The account {account} does not exist. Run setup_mifos first."
        if action == ESCROW_WITHDRAWAL and Decimal(payload["amount"]) > self.balance(account):
            return "Not enough money in the account."
        return ""

    def _customer_problem(self, action: str, payload: dict) -> str:
        clients = self.records.filter(kind="client")
        exists = clients.filter(reference=payload["customer"]).exists()
        if action == CUSTOMER_CREATE and exists:
            return f"Client with externalId `{payload['customer']}` already exists"
        if action == CUSTOMER_UPDATE and not exists:
            return "Client does not exist"
        others = clients.exclude(reference=payload["customer"])
        if action != CUSTOMER_CLOSE and others.filter(data__phone=payload["phone"]).exists():
            return f"Client with mobileNo `{payload['phone']}` already exists"
        return ""

    def _customer(self, action: str, payload: dict) -> dict:
        reference = payload["customer"]
        if action == CUSTOMER_CLOSE:
            data = {"name": DELETED_NAME, "phone": None, "closed": True}
        else:
            data = {"name": payload["name"], "phone": payload["phone"], "closed": False}
        if action == CUSTOMER_CREATE:
            client = self.records.create(kind="client", reference=reference, data=data)
        else:
            client = self.records.filter(kind="client", reference=reference).first()
            if client is None:
                return {"skipped": "There is no such customer."}
            client.data = data
            client.save()
        return {"clientId": client.pk}

    # --- Loans ---

    def _loan_record(self, reference: str):
        return self.records.filter(kind="loan", reference=reference).first()

    def _loan_problem(self, action: str, payload: dict) -> str:
        loan = self._loan_record(payload["loan"])
        if action == LOAN_CREATE:
            if loan:
                return f"Loan with externalId `{payload['loan']}` already exists"
            client = self.records.filter(kind="client", reference=payload["customer"])
            return "" if client.exists() else "Mifos has no customer for this loan yet."
        needed = "created" if action == LOAN_APPROVE else "approved"
        if loan is None or loan.data["stage"] != needed:
            return f"The loan is not {needed}."
        return ""

    def _loan(self, action: str, payload: dict) -> dict:
        if action == LOAN_CREATE:
            data = {**payload, "stage": "created"}
            loan = self.records.create(kind="loan", reference=payload["loan"], data=data)
        else:
            loan = self._loan_record(payload["loan"])
            stage = "approved" if action == LOAN_APPROVE else "active"
            loan.data |= {"stage": stage, "date": payload["date"]}
            loan.save()
        return {"loanId": loan.pk}

    def loan(self, reference: str) -> MifosLoan | None:
        self._fail_on_purpose()
        record = self._loan_record(reference)
        if record is None:
            return None
        data = record.data
        schedule = self.preview_schedule(
            amount=Decimal(data["amount"]),
            rate_pct=Decimal(data["rate_pct"]),
            months=data["months"],
            start=date.fromisoformat(data["date"]),
        )
        return MifosLoan(data["stage"] == "active", schedule)

    def escrow_balance(self, account: str) -> Decimal:
        self._fail_on_purpose()
        return self.balance(account)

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
