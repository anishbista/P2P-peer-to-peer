"""What our code may ask of Mifos. `live.py` and `mock.py` both offer exactly this."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from core.exceptions import DomainError

CURRENCY = "NPR"
# Our names for the items in Mifos, saved there as their external id.
LOAN_PRODUCT = "p2p-personal-loan"
LOAN_PRODUCT_NAME = "P2P Personal Loan"
# Only for schedule previews, and without limits: Mifos refuses a preview outside the limits of
# its product, but the decision rules must be able to see such a loan to say what is wrong.
PREVIEW_PRODUCT = "p2p-preview"
PREVIEW_PRODUCT_NAME = "P2P Preview"
ESCROW_PRODUCT_NAME = "Escrow"
TRUSTEE = "p2p-escrow-trustee"
TRUSTEE_NAME = "P2P Escrow Trustee"
LENDERS_ESCROW = "lenders-escrow"
BORROWERS_ESCROW = "borrowers-escrow"
ESCROW_ACCOUNTS = [LENDERS_ESCROW, BORROWERS_ESCROW]

# What Mifos shows after a user is deleted here.
DELETED_NAME = "Deleted user"

# Changes that can be put in the outbox.
PRODUCT_TERMS = "loan_product.terms"
ESCROW_DEPOSIT = "escrow.deposit"
ESCROW_WITHDRAWAL = "escrow.withdrawal"
CUSTOMER_CREATE = "customer.create"
CUSTOMER_UPDATE = "customer.update"
CUSTOMER_CLOSE = "customer.close"
LOAN_CREATE = "loan.create"
LOAN_APPROVE = "loan.approve"
LOAN_DISBURSE = "loan.disburse"
LOAN_REPAY = "loan.repay"
LOAN_PAY_OFF = "loan.pay_off"
LOAN_WRITE_OFF = "loan.write_off"
LOAN_RECOVER = "loan.recover"
# Money from the borrower.
LOAN_PAYMENTS = [LOAN_REPAY, LOAN_PAY_OFF, LOAN_RECOVER]
LOAN_ACTIONS = [LOAN_CREATE, LOAN_APPROVE, LOAN_DISBURSE, *LOAN_PAYMENTS, LOAN_WRITE_OFF]
ACTIONS = {
    PRODUCT_TERMS: "Loan limits and highest rate",
    ESCROW_DEPOSIT: "Money into escrow",
    ESCROW_WITHDRAWAL: "Money out of escrow",
    CUSTOMER_CREATE: "New customer",
    CUSTOMER_UPDATE: "Customer's name and phone",
    CUSTOMER_CLOSE: "Close a deleted user's customer",
    LOAN_CREATE: "New loan",
    LOAN_APPROVE: "Approve the loan",
    LOAN_DISBURSE: "Loan paid out",
    LOAN_REPAY: "Instalment paid",
    LOAN_PAY_OFF: "Whole loan paid back early",
    LOAN_WRITE_OFF: "Loan written off",
    LOAN_RECOVER: "Instalment paid after the write-off",
}


class MifosUnavailable(DomainError):
    """No clear answer. The change may or may not have arrived: repeat it with the same key."""

    status_code = 503

    def __init__(self, message: str):
        super().__init__("mifos_unavailable", message)


class MifosRefused(DomainError):
    """Mifos said no and saved nothing. `replayed`: it only repeated its answer to an old try."""

    def __init__(self, message: str, *, replayed: bool = False):
        super().__init__("mifos_refused", message)
        self.replayed = replayed


@dataclass(frozen=True)
class MifosStatus:
    version: str
    business_date: date


@dataclass(frozen=True)
class SetupItem:
    name: str
    created: bool


@dataclass(frozen=True)
class ProductTerms:
    min_loan_amount: Decimal
    min_term_months: int
    max_term_months: int
    max_rate_pct: Decimal


@dataclass(frozen=True)
class Instalment:
    number: int
    due_date: date
    principal: Decimal
    interest: Decimal
    balance: Decimal

    @property
    def amount(self) -> Decimal:
        return self.principal + self.interest


@dataclass(frozen=True)
class Schedule:
    instalments: list[Instalment]

    @property
    def monthly_amount(self) -> Decimal:
        """The usual instalment. The last one can differ by a few paisa."""
        return self.instalments[0].amount

    @property
    def total_interest(self) -> Decimal:
        return sum((item.interest for item in self.instalments), Decimal(0))


@dataclass(frozen=True)
class MifosLoan:
    is_active: bool
    schedule: Schedule
    # Paid back completely.
    is_closed: bool = False
    is_written_off: bool = False
    # Of the money lent, without interest: still owed, and given up by a write-off.
    principal_left: Decimal = Decimal(0)
    principal_written_off: Decimal = Decimal(0)
    interest_paid: Decimal = Decimal(0)
    # Paid after a write-off, with interest. Mifos does not count it in `interest_paid`.
    recovered: Decimal = Decimal(0)


@dataclass(frozen=True)
class Payoff:
    """What closes a loan on one day: all that is still owed, and the interest up to that day."""

    principal: Decimal
    interest: Decimal

    @property
    def amount(self) -> Decimal:
        return self.principal + self.interest


class MifosClient(ABC):
    @abstractmethod
    def status(self) -> MifosStatus:
        """Raises MifosUnavailable when there is no connection."""

    @abstractmethod
    def setup(self, terms: ProductTerms) -> list[SetupItem]:
        """Create what is missing and correct the loan product. Safe to run again."""

    @abstractmethod
    def preview_schedule(
        self, *, amount: Decimal, rate_pct: Decimal, months: int, start: date
    ) -> Schedule:
        """The schedule of a loan paid out on `start`. Saves nothing."""

    @abstractmethod
    def loan(self, reference: str) -> MifosLoan | None:
        """The loan with our reference as it is in Mifos now. None: it is not there."""

    @abstractmethod
    def payoff(self, reference: str, on: date) -> Payoff:
        """What would close the loan with our reference on this day. Not for a future day."""

    @abstractmethod
    def escrow_balance(self, account: str) -> Decimal:
        """What Mifos has on one of the two escrow accounts."""

    @abstractmethod
    def set_business_date(self, date: date | None) -> None:
        """Move Mifos to this date. None: follow the calendar again."""

    @abstractmethod
    def run_end_of_day(self) -> None:
        """Let Mifos close the day before its business date. Returns when it is done."""

    @abstractmethod
    def apply(self, action: str, payload: dict, *, key: str) -> dict:
        """Do one change from the outbox. The same key never does it twice."""
