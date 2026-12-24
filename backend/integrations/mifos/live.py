"""Talks to a running Mifos (Apache Fineract 1.16.1) over its REST API."""

import base64
import json
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.utils import timezone

from core.clock import today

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
    LOAN_DISBURSE,
    LOAN_PAY_OFF,
    LOAN_PAYMENTS,
    LOAN_PRODUCT,
    LOAN_PRODUCT_NAME,
    LOAN_RECOVER,
    LOAN_REPAY,
    LOAN_WRITE_OFF,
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
    Payoff,
    ProductTerms,
    Schedule,
    SetupItem,
)

CLOSURE_CODE = "ClientClosureReason"
NAME_LENGTH = 160  # the most Mifos can keep

TIMEOUT = 30
END_OF_DAY_JOB = "LA_ECOB"  # shown in Mifos as "Loan COB"
END_OF_DAY_TIMEOUT = 60
STATUS_TIMEOUT = 3  # A staff page waits for this one.
# Not an answer about the change itself: wrong login, "still busy with this key", too many calls.
TRY_LATER = {401, 425, 429}
# Comes with every new Mifos. Escrow moves must name a payment type.
PAYMENT_TYPE = "Money Transfer"
# Mifos adds this header when it repeats the answer it gave to the same key before.
REPLAYED = "x-served-from-cache"
DATE_SWITCH = "configurations/name/enable-business-date"
FORMAT = {"locale": "en", "dateFormat": "yyyy-MM-dd"}


def _date(parts: list[int]) -> date:
    return date(*parts)


def _message(raw: bytes) -> str:
    """The most useful sentence in a Mifos error."""
    try:
        body = json.loads(raw)
        errors = body.get("errors") or [body]
        return "; ".join(
            e.get("defaultUserMessage") or e.get("developerMessage") or "" for e in errors
        ) or str(body)
    except (ValueError, AttributeError):
        return raw.decode(errors="replace")[:300] or "No reason given."


def _code(template: dict, options: str, code: str):
    """The number Mifos uses for a choice, read from its own list."""
    for option in template[options]:
        if option["code"] == code:
            return option.get("id", code)
    raise MifosRefused(f"This Mifos version has no {code} in {options}.")


class LiveMifos(MifosClient):
    def __init__(self):
        login = f"{settings.MIFOS_USER}:{settings.MIFOS_PASSWORD}".encode()
        self._headers = {
            "Authorization": f"Basic {base64.b64encode(login).decode()}",
            "Fineract-Platform-TenantId": settings.MIFOS_TENANT,
            "Content-Type": "application/json",
        }
        self._tls = ssl.create_default_context()
        if not settings.MIFOS_VERIFY_TLS:
            self._tls.check_hostname = False
            self._tls.verify_mode = ssl.CERT_NONE

    # --- Calls ---

    def _call(self, method: str, path: str, body=None, *, key: str = "", timeout=TIMEOUT):
        headers = dict(self._headers)
        if key:
            headers["Idempotency-Key"] = key
        request = urllib.request.Request(
            f"{settings.MIFOS_URL}/{path}",
            data=None if body is None else json.dumps(body, cls=DjangoJSONEncoder).encode(),
            headers=headers,
            method=method,
        )
        try:
            with urllib.request.urlopen(request, context=self._tls, timeout=timeout) as response:
                return json.loads(response.read() or b"null", parse_float=Decimal)
        except urllib.error.HTTPError as error:
            replayed = error.headers.get(REPLAYED) == "true"
            message = f"{error.code}: {_message(error.read())}"
            # A server error is unclear, unless Mifos says it is what it saved for this key.
            if error.code in TRY_LATER or (error.code >= 500 and not replayed):
                raise MifosUnavailable(message) from error
            raise MifosRefused(message, replayed=replayed) from error
        except (OSError, ValueError) as error:
            raise MifosUnavailable(f"No answer from Mifos: {error}") from error

    def _get(self, path: str, **options):
        return self._call("GET", f"api/v1/{path}", **options)

    def _find(self, path: str):
        """The record, or None when Mifos has no such one."""
        try:
            return self._get(path)
        except MifosRefused as error:
            if error.message.startswith("404"):
                return None
            raise

    def _change(self, method: str, path: str, body: dict, *, key: str = ""):
        return self._call(method, f"api/v1/{path}", body, key=key or str(uuid.uuid4()))

    # --- Status ---

    def status(self) -> MifosStatus:
        info = self._call("GET", "actuator/info", timeout=STATUS_TIMEOUT)
        business_date = timezone.localdate()
        if self._get(DATE_SWITCH, timeout=STATUS_TIMEOUT)["enabled"]:
            saved = self._get("businessdate/BUSINESS_DATE", timeout=STATUS_TIMEOUT)
            business_date = _date(saved["date"])
        return MifosStatus(info["git"]["commit"]["id"]["describe"], business_date)

    # --- Demo clock ---

    def set_business_date(self, date: date | None) -> None:
        """Off, Mifos follows the calendar. It is set first, so it never shows an old date."""
        body = {"type": "BUSINESS_DATE", "date": date or timezone.localdate(), **FORMAT}
        self._change("PUT", DATE_SWITCH, {"enabled": True})
        self._change("POST", "businessdate", body)
        if date is None:
            self._change("PUT", DATE_SWITCH, {"enabled": False})

    def run_end_of_day(self) -> None:
        jobs = self._get("jobs")
        path = next(f"jobs/{j['jobId']}" for j in jobs if j["shortName"] == END_OF_DAY_JOB)
        before = self._get(path).get("lastRunHistory")
        self._change("POST", f"{path}?command=executeJob", {})
        give_up = time.monotonic() + END_OF_DAY_TIMEOUT
        while time.monotonic() < give_up:
            job = self._get(path)
            last = job.get("lastRunHistory")
            if last != before and not job["currentlyRunning"]:
                if last["status"] != "success":
                    raise MifosRefused("The end-of-day job of Mifos failed.")
                return
            time.sleep(0.3)
        raise MifosUnavailable("The end-of-day job of Mifos is still running.")

    # --- One-time setup ---

    def setup(self, terms: ProductTerms) -> list[SetupItem]:
        items = [
            self._setup_currency(),
            self._setup_loan_product(terms),
            self._setup_preview_product(terms),
        ]
        product, created = self._setup_escrow_product()
        items.append(SetupItem(f"Savings product {ESCROW_PRODUCT_NAME}", created))
        client = self._find(f"clients/external-id/{TRUSTEE}")
        items.append(SetupItem(f"Client {TRUSTEE_NAME}", client is None))
        client_id = client["id"] if client else self._create_trustee()
        items += [self._setup_escrow_account(name, client_id, product) for name in ESCROW_ACCOUNTS]
        return items

    def _setup_currency(self) -> SetupItem:
        chosen = [c["code"] for c in self._get("currencies")["selectedCurrencyOptions"]]
        if CURRENCY not in chosen:
            self._change("PUT", "currencies", {"currencies": [*chosen, CURRENCY]})
        return SetupItem(f"Currency {CURRENCY}", CURRENCY not in chosen)

    @staticmethod
    def _terms_body(terms: ProductTerms) -> dict:
        low, high = terms.min_term_months, terms.max_term_months
        return {
            "principal": terms.min_loan_amount,
            "minNumberOfRepayments": low,
            "numberOfRepayments": min(max(12, low), high),
            "maxNumberOfRepayments": high,
            "interestRatePerPeriod": terms.max_rate_pct,
            "maxInterestRatePerPeriod": terms.max_rate_pct,
            "locale": "en",
        }

    def _setup_loan_product(self, terms: ProductTerms) -> SetupItem:
        label = f"Loan product {LOAN_PRODUCT_NAME}"
        if self._find(f"loanproducts/external-id/{LOAN_PRODUCT}"):
            self._change("PUT", f"loanproducts/external-id/{LOAN_PRODUCT}", self._terms_body(terms))
            return SetupItem(label, created=False)
        names = {"name": LOAN_PRODUCT_NAME, "shortName": "P2PL", "externalId": LOAN_PRODUCT}
        self._create_loan_product(names | self._terms_body(terms))
        return SetupItem(label, created=True)

    def _setup_preview_product(self, terms: ProductTerms) -> SetupItem:
        label = f"Loan product {PREVIEW_PRODUCT_NAME}"
        if self._find(f"loanproducts/external-id/{PREVIEW_PRODUCT}"):
            return SetupItem(label, created=False)
        names = {"name": PREVIEW_PRODUCT_NAME, "shortName": "P2PV", "externalId": PREVIEW_PRODUCT}
        body = self._terms_body(terms)
        for limit in ("minNumberOfRepayments", "maxNumberOfRepayments", "maxInterestRatePerPeriod"):
            del body[limit]
        self._create_loan_product(names | body)
        return SetupItem(label, created=True)

    def _create_loan_product(self, names_and_terms: dict):
        template = self._get("loanproducts/template")
        body = names_and_terms | {
            "currencyCode": CURRENCY,
            "digitsAfterDecimal": 2,
            "inMultiplesOf": 0,
            "repaymentEvery": 1,
            "repaymentFrequencyType": _code(
                template,
                "repaymentFrequencyTypeOptions",
                "repaymentFrequency.periodFrequencyType.months",
            ),
            "interestRateFrequencyType": _code(
                template,
                "interestRateFrequencyTypeOptions",
                "interestRateFrequency.periodFrequencyType.years",
            ),
            "amortizationType": _code(
                template, "amortizationTypeOptions", "amortizationType.equal.installments"
            ),
            "interestType": _code(
                template, "interestTypeOptions", "interestType.declining.balance"
            ),
            "interestCalculationPeriodType": _code(
                template,
                "interestCalculationPeriodTypeOptions",
                "interestCalculationPeriodType.same.as.repayment.period",
            ),
            "daysInMonthType": _code(template, "daysInMonthTypeOptions", "DaysInMonthType.days360"),
            "daysInYearType": _code(template, "daysInYearTypeOptions", "DaysInYearType.days360"),
            "transactionProcessingStrategyCode": "mifos-standard-strategy",
            "loanScheduleType": "CUMULATIVE",
            "isInterestRecalculationEnabled": False,
            "accountingRule": _code(template, "accountingRuleOptions", "accountingRuleType.none"),
        }
        self._change("POST", "loanproducts", body)

    def _setup_escrow_product(self) -> tuple[int, bool]:
        for product in self._get("savingsproducts"):
            if product["name"] == ESCROW_PRODUCT_NAME:
                return product["id"], False
        template = self._get("savingsproducts/template")
        body = {
            "name": ESCROW_PRODUCT_NAME,
            "shortName": "ESCR",
            "currencyCode": CURRENCY,
            "digitsAfterDecimal": 2,
            "inMultiplesOf": 0,
            "nominalAnnualInterestRate": 0,
            "interestCompoundingPeriodType": _code(
                template,
                "interestCompoundingPeriodTypeOptions",
                "savings.interest.period.savingsCompoundingInterestPeriodType.monthly",
            ),
            "interestPostingPeriodType": _code(
                template,
                "interestPostingPeriodTypeOptions",
                "savings.interest.posting.period.savingsPostingInterestPeriodType.monthly",
            ),
            "interestCalculationType": _code(
                template,
                "interestCalculationTypeOptions",
                "savingsInterestCalculationType.dailybalance",
            ),
            "interestCalculationDaysInYearType": _code(
                template,
                "interestCalculationDaysInYearTypeOptions",
                "savingsInterestCalculationDaysInYearType.days365",
            ),
            "accountingRule": _code(template, "accountingRuleOptions", "accountingRuleType.none"),
            "locale": "en",
        }
        return self._change("POST", "savingsproducts", body)["resourceId"], True

    def _create_trustee(self) -> int:
        template = self._get("clients/template")
        body = {
            "officeId": template["officeId"],
            "fullname": TRUSTEE_NAME,
            "externalId": TRUSTEE,
            "legalFormId": _code(template, "clientLegalFormOptions", "legalFormType.entity"),
            "active": True,
            "activationDate": today(),
            **FORMAT,
        }
        return self._change("POST", "clients", body)["clientId"]

    def _setup_escrow_account(self, name: str, client_id: int, product_id: int) -> SetupItem:
        path = f"savingsaccounts/external-id/{name}"
        account = self._find(path)
        created = account is None
        if created:
            body = {
                "clientId": client_id,
                "productId": product_id,
                "externalId": name,
                "submittedOnDate": today(),
                **FORMAT,
            }
            self._change("POST", "savingsaccounts", body)
            account = self._get(path)
        # Also finishes an account that an interrupted run left half-made.
        status = account["status"]
        if status["submittedAndPendingApproval"]:
            self._change("POST", f"{path}?command=approve", {"approvedOnDate": today(), **FORMAT})
        if not status["active"]:
            self._change("POST", f"{path}?command=activate", {"activatedOnDate": today(), **FORMAT})
        return SetupItem(f"Account {name}", created)

    # --- Schedule ---

    def preview_schedule(
        self, *, amount: Decimal, rate_pct: Decimal, months: int, start: date
    ) -> Schedule:
        product = self._find(f"loanproducts/external-id/{PREVIEW_PRODUCT}")
        trustee = self._find(f"clients/external-id/{TRUSTEE}")
        if product is None or trustee is None:
            raise MifosRefused("Mifos is not set up yet. Run setup_mifos first.")
        # Mifos wants a client even for a preview. It has no effect on the numbers.
        body = self._loan_body(product, trustee["id"], amount, rate_pct, months, start)
        body["submittedOnDate"] = min(start, today())
        return self._schedule(
            self._call("POST", "api/v1/loans?command=calculateLoanSchedule", body)
        )

    @staticmethod
    def _loan_body(
        product: dict, client_id: int, amount, rate_pct, months: int, start: date | str
    ) -> dict:
        return {
            "productId": product["id"],
            "clientId": client_id,
            "loanType": "individual",
            "principal": amount,
            "loanTermFrequency": months,
            "loanTermFrequencyType": product["repaymentFrequencyType"]["id"],
            "numberOfRepayments": months,
            "repaymentEvery": 1,
            "repaymentFrequencyType": product["repaymentFrequencyType"]["id"],
            "interestRatePerPeriod": rate_pct,
            "amortizationType": product["amortizationType"]["id"],
            "interestType": product["interestType"]["id"],
            "interestCalculationPeriodType": product["interestCalculationPeriodType"]["id"],
            "transactionProcessingStrategyCode": product["transactionProcessingStrategyCode"],
            "expectedDisbursementDate": start,
            "submittedOnDate": start,
            **FORMAT,
        }

    @staticmethod
    def _schedule(answer: dict) -> Schedule:
        return Schedule(
            [
                Instalment(
                    number=period["period"],
                    due_date=_date(period["dueDate"]),
                    principal=Decimal(period["principalDue"]),
                    interest=Decimal(period["interestDue"]),
                    balance=Decimal(period["principalLoanBalanceOutstanding"]),
                )
                for period in answer["periods"]
                if "period" in period  # The first line is the payout, not an instalment.
            ]
        )

    # --- Looking at the books ---

    def loan(self, reference: str) -> MifosLoan | None:
        path = f"loans/external-id/{urllib.parse.quote(reference, safe='')}"
        found = self._find(f"{path}?associations=repaymentSchedule")
        if found is None:
            return None
        status, books = found["status"], found.get("summary") or {}
        schedule = self._schedule(found["repaymentSchedule"])
        return MifosLoan(
            status["active"],
            schedule,
            is_closed=status["closedObligationsMet"],
            is_written_off=status["closedWrittenOff"],
            principal_left=Decimal(books.get("principalOutstanding") or 0),
            principal_written_off=Decimal(books.get("principalWrittenOff") or 0),
            interest_paid=Decimal(books.get("interestPaid") or 0),
            recovered=Decimal(books.get("totalRecovered") or 0),
        )

    def payoff(self, reference: str, on: date) -> Payoff:
        """Mifos calls it a foreclosure. Its "prepayLoan" asks for the interest of all months."""
        loan = urllib.parse.quote(reference, safe="")
        query = urllib.parse.urlencode({"command": "foreclosure", "transactionDate": on, **FORMAT})
        found = self._get(f"loans/external-id/{loan}/transactions/template?{query}")
        return Payoff(Decimal(found["principalPortion"]), Decimal(found["interestPortion"]))

    def escrow_balance(self, account: str) -> Decimal:
        found = self._find(f"savingsaccounts/external-id/{urllib.parse.quote(account, safe='')}")
        if found is None:
            raise MifosRefused("Mifos is not set up yet. Run setup_mifos first.")
        return Decimal(found["summary"].get("accountBalance") or 0)

    # --- Changes from the outbox ---

    def _payment_type(self) -> int:
        for kind in self._get("paymenttypes"):
            if kind["name"] == PAYMENT_TYPE:
                return kind["id"]
        raise MifosRefused(f'Mifos has no payment type "{PAYMENT_TYPE}".')

    def apply(self, action: str, payload: dict, *, key: str) -> dict:
        if action == PRODUCT_TERMS:
            path = f"loanproducts/external-id/{LOAN_PRODUCT}"
            if not self._find(path):
                # setup_mifos will create it with the settings of that moment.
                return {"skipped": "The loan product does not exist yet."}
            return self._change("PUT", path, self._terms_body(ProductTerms(**payload)), key=key)
        if action in (CUSTOMER_CREATE, CUSTOMER_UPDATE, CUSTOMER_CLOSE):
            return self._customer(action, payload, key)
        if action in LOAN_ACTIONS:
            return self._loan(action, payload, key)
        command = {ESCROW_DEPOSIT: "deposit", ESCROW_WITHDRAWAL: "withdrawal"}[action]
        account = urllib.parse.quote(payload["account"], safe="")
        body = {
            "transactionDate": payload["date"],
            "transactionAmount": payload["amount"],
            "paymentTypeId": self._payment_type(),
            "note": payload["reference"],
            **FORMAT,
        }
        path = f"savingsaccounts/external-id/{account}/transactions?command={command}"
        return self._change("POST", path, body, key=key)

    def _loan(self, action: str, payload: dict, key: str) -> dict:
        if action == LOAN_CREATE:
            product = self._find(f"loanproducts/external-id/{LOAN_PRODUCT}")
            client = self._find(f"clients/external-id/{payload['customer']}")
            if product is None or client is None:
                missing = "loan product" if product is None else "customer"
                raise MifosRefused(f"Mifos has no {missing} for this loan yet.")
            body = self._loan_body(
                product,
                client["id"],
                payload["amount"],
                payload["rate_pct"],
                payload["months"],
                payload["date"],
            )
            body["externalId"] = payload["loan"]
            return {"loanId": self._change("POST", "loans", body, key=key)["loanId"]}
        path = f"loans/external-id/{urllib.parse.quote(payload['loan'], safe='')}"
        if action in (*LOAN_PAYMENTS, LOAN_WRITE_OFF):
            body = {"transactionDate": payload["date"], "note": payload["reference"], **FORMAT}
            command = {
                LOAN_REPAY: "repayment",
                LOAN_PAY_OFF: "foreclosure",  # Mifos works out the amount itself, for that day
                LOAN_WRITE_OFF: "writeoff",  # all that is left, with the interest to come
                LOAN_RECOVER: "recoverypayment",  # it refuses a "repayment" after a write-off
            }[action]
            if action in (LOAN_REPAY, LOAN_RECOVER):
                body["transactionAmount"] = payload["amount"]
                body["paymentTypeId"] = self._payment_type()
            answer = self._change("POST", f"{path}/transactions?command={command}", body, key=key)
            return {"loanId": answer["loanId"]}
        command, day = {
            LOAN_APPROVE: ("approve", "approvedOnDate"),
            LOAN_DISBURSE: ("disburse", "actualDisbursementDate"),
        }[action]
        body = {day: payload["date"], **FORMAT}
        answer = self._change("POST", f"{path}?command={command}", body, key=key)
        return {"loanId": answer["loanId"]}

    def _customer(self, action: str, payload: dict, key: str) -> dict:
        """Returns only the number: the full answer would repeat the name and phone."""
        path = f"clients/external-id/{payload['customer']}"
        if action == CUSTOMER_CLOSE:
            return self._close_customer(path, key)
        body = {"fullname": payload["name"][:NAME_LENGTH], "mobileNo": payload["phone"]}
        if action == CUSTOMER_UPDATE:
            return {"clientId": self._change("PUT", path, body, key=key)["clientId"]}
        template = self._get("clients/template")
        body |= {
            "officeId": template["officeId"],
            "externalId": payload["customer"],
            "legalFormId": _code(template, "clientLegalFormOptions", "legalFormType.person"),
            "active": True,
            "activationDate": today(),
            **FORMAT,
        }
        return {"clientId": self._change("POST", "clients", body, key=key)["clientId"]}

    def _close_customer(self, path: str, key: str) -> dict:
        if not self._find(path):
            return {"skipped": "There is no such customer."}
        reason = self._closure_reason()
        self._change("PUT", path, {"fullname": DELETED_NAME, "mobileNo": None}, key=key)
        body = {"closureDate": today(), "closureReasonId": reason, **FORMAT}
        return {
            "clientId": self._change("POST", f"{path}?command=close", body, key=key)["clientId"]
        }

    def _closure_reason(self) -> int:
        """Mifos wants a reason from its own list, and that list starts empty."""
        code = next(c["id"] for c in self._get("codes") if c["name"] == CLOSURE_CODE)
        for value in self._get(f"codes/{code}/codevalues"):
            if value["name"] == DELETED_NAME:
                return value["id"]
        body = {"name": DELETED_NAME, "isActive": True}
        return self._change("POST", f"codes/{code}/codevalues", body)["subResourceId"]
