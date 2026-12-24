"""The daily check: do our books and the books of Mifos say the same?

It only looks and never corrects anything. "Could not compare" is not "good": when Mifos does not
answer, or a change is still on its way there, the result says so.
"""

from dataclasses import asdict, dataclass
from datetime import timedelta
from decimal import Decimal

from django.db.models import Sum

from cde.engine import rupees
from core.services import platform_settings
from integrations import services as integrations
from integrations.mifos.interface import ESCROW_ACCOUNTS, MifosLoan, MifosRefused, MifosUnavailable
from loans.models import Loan
from money import services as money
from recovery.models import LossRecord

LOANS, ESCROW, OUTBOX = "Loans", "Escrow", "Changes for Mifos"
PROBLEM, UNKNOWN = "PROBLEM", "UNKNOWN"
# How far `money.split` can leave a lender from their exact part, because of whole paisa. Measured
# over thousands of loans: below 1 paisa of the money lent, and at most 17 paisa of the interest.
PRINCIPAL_OFF, INTEREST_OFF = Decimal("0.01"), Decimal(1)


@dataclass(frozen=True)
class Finding:
    area: str
    level: str
    text: str


def run() -> tuple[int, list[dict]]:
    """(loans that are equal, what was found with the problems first)."""
    equal, findings = _check_loans()
    findings += _check_escrow() + _check_outbox()
    findings.sort(key=lambda finding: finding.level != PROBLEM)
    return equal, [asdict(finding) for finding in findings]


# --- Loans ---


def _unfair(shares, holdings) -> list[str]:
    """Money that went to the wrong lender leaves every total right, so each one counts too."""
    whole = sum(holding.share for holding in holdings)
    principal = sum(holding.principal for holding in holdings)
    interest = sum(holding.interest for holding in holdings)
    return [
        f"User {share.lender_id} did not get exactly their part"
        for share, holding in zip(shares, holdings, strict=True)
        if abs(holding.principal * whole - holding.share * principal) > PRINCIPAL_OFF * whole
        or abs(holding.interest * whole - holding.share * interest) > INTEREST_OFF * whole
    ]


def _own_problems(loan: Loan) -> list[str]:
    """What cannot be right by our records alone."""
    problems = []
    shares, holdings = money.holdings_of(loan)
    owned = sum((share.amount for share in shares), Decimal(0))
    if owned != loan.amount:
        problems.append(f"the shares add up to NPR {rupees(owned)}, not {rupees(loan.amount)}")
    problems += _unfair(shares, holdings)
    for repayment in loan.repayments.filter(move__status="DONE").annotate(
        principals=Sum("parts__principal"), interests=Sum("parts__interest")
    ):
        if (repayment.principals, repayment.interests) != (repayment.principal, repayment.interest):
            problems.append(f"{repayment} was not divided exactly")
    return problems


def _lenders_still_own(loan: Loan) -> Decimal:
    """From the shares and parts of the lenders, not from what the borrower paid."""
    _, holdings = money.holdings_of(loan)
    return sum((holding.share - holding.principal for holding in holdings), Decimal(0))


def _interest(repayments) -> Decimal:
    return repayments.aggregate(total=Sum("interest"))["total"] or Decimal(0)


def _differences(loan: Loan, found: MifosLoan) -> list[str]:
    """Our numbers beside those of Mifos."""
    ours = _lenders_still_own(loan)
    arrived = loan.repayments.filter(move__status="DONE")
    if loan.status != Loan.Status.WRITTEN_OFF:
        rows = [
            ("lenders still own", ours, found.principal_left),
            ("interest paid", _interest(arrived), found.interest_paid),
        ]
    else:
        lost = LossRecord.objects.filter(write_off__loan=loan)
        given_up = lost.aggregate(total=Sum("amount"))["total"] or Decimal(0)
        since = lost.order_by("created_at").values_list("created_at", flat=True).first()
        later = arrived.filter(created_at__gt=since) if since else arrived.none()
        before = arrived.exclude(pk__in=later.values("pk"))
        rows = [
            ("interest paid before the write-off", _interest(before), found.interest_paid),
            ("lenders lost", given_up, found.principal_written_off),
            (
                "paid after the write-off",
                sum((r.amount for r in later), Decimal(0)),
                found.recovered,
            ),
            (
                "lenders still own",
                ours,
                given_up - sum((r.principal for r in later), Decimal(0)),
            ),
        ]
    problems = [
        f"{label} NPR {rupees(mine)}, but it should be NPR {rupees(theirs)}"
        for label, mine, theirs in rows
        if mine != theirs
    ]
    if (loan.status == Loan.Status.CLOSED) != found.is_closed:
        problems.append("it is closed on one side only")
    if (loan.status == Loan.Status.WRITTEN_OFF) != found.is_written_off:
        problems.append("it is written off on one side only")
    return problems


def _compare(loan: Loan) -> Finding | None:
    """Money can move while we look, so a difference counts only when a second look finds it too."""
    for _ in range(2):
        loan.refresh_from_db()
        found = integrations.loan_in_mifos(str(loan.pk))
        if not integrations.loan_is_up_to_date(loan.borrower_id):
            text = f"{loan}: a change is still on its way to Mifos"
            return Finding(LOANS, UNKNOWN, text)
        if found is None:
            return Finding(LOANS, PROBLEM, f"{loan}: Mifos does not have it")
        problems = _differences(loan, found)
        if not problems:
            return None
    return Finding(LOANS, PROBLEM, f"{loan}: {'; '.join(problems)}")


def _check_loans() -> tuple[int, list[Finding]]:
    findings, equal, silent = [], 0, ""
    for loan in Loan.objects.order_by("created_at"):
        own = _own_problems(loan)
        if own:
            findings.append(Finding(LOANS, PROBLEM, f"{loan}: {'; '.join(own)}"))
        if silent:
            continue
        try:
            found = _compare(loan)
        except (MifosUnavailable, MifosRefused) as error:
            silent = error.message
            continue
        if found:
            findings.append(found)
        elif not own:
            equal += 1
    if silent:
        text = f"Mifos did not answer, so not every loan was compared: {silent}"
        findings.append(Finding(LOANS, UNKNOWN, text))
    return equal, findings


# --- Escrow and outbox ---


def _check_escrow() -> list[Finding]:
    findings, stays = [], money.in_escrow()
    for account in ESCROW_ACCOUNTS:
        books = money.compare_escrow(account)
        if books.problem:
            text = f"{books.name}: Mifos did not answer: {books.problem}"
            findings.append(Finding(ESCROW, UNKNOWN, text))
        elif books.waiting:
            text = f"{books.name}: {books.waiting} changes are still on their way to Mifos"
            findings.append(Finding(ESCROW, UNKNOWN, text))
        elif not books.same:
            text = f"{books.name}: NPR {rupees(books.ours)} by our records, "
            text += f"but NPR {rupees(books.in_mifos)} in Mifos"
            findings.append(Finding(ESCROW, PROBLEM, text))
        expected = sum((stay.amount for stay in stays if stay.account == account), Decimal(0))
        if books.ours != expected:
            text = f"{books.name}: it holds NPR {rupees(books.ours)}, "
            text += f"but NPR {rupees(expected)} is on its way to someone"
            findings.append(Finding(ESCROW, PROBLEM, text))
    for stay in stays:
        if stay.is_overdue:
            text = f"NPR {rupees(stay.amount)} of {stay.request} is in escrow since {stay.since}"
            findings.append(Finding(ESCROW, PROBLEM, text))
    return findings


def _check_outbox() -> list[Finding]:
    longest = platform_settings()["outbox_stuck_minutes"]
    stuck = integrations.stuck_items(timedelta(minutes=longest))
    return [
        Finding(
            OUTBOX,
            PROBLEM,
            f"Outbox item {item.pk} ({item.get_action_display()}): "
            + ("Mifos refused it" if item.status == "refused" else f"waits for over {longest} min"),
        )
        for item in stuck
    ]
