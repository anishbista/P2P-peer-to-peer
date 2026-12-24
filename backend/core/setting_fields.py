"""What each platform setting is. The values are in the database, first loaded from
seed/platform_settings.json. Adding a setting needs a line here and in the seed file."""

from dataclasses import dataclass

GRADES = ["A", "B", "C", "NEW"]
APPROVAL_MODES = ["WHEN_NEEDED", "ALWAYS"]


@dataclass(frozen=True)
class SettingField:
    label: str
    kind: str  # money, whole, percent, mode or text
    group: str = ""
    low: int = 1
    high: int | None = None


BORROW, LEND, LOAN, DECISION, STAFF, CARE = (
    "Borrowers",
    "Lenders",
    "Loans and listings",
    "Decisions",
    "When staff must approve",
    "Complaints and daily check",
)

BASE_FIELDS = {
    "currency": SettingField("Currency", "text", LOAN),
    "borrower_cap_with_salary_or_business_account": SettingField(
        "Most a borrower with a salary or business account can owe", "money", BORROW
    ),
    "borrower_cap_other": SettingField("Most any other borrower can owe", "money", BORROW),
    "starter_limit_no_history": SettingField(
        "Most a borrower without credit history can owe", "money", BORROW
    ),
    "max_open_borrow_requests": SettingField(
        "Most open borrow requests one person can have", "whole", BORROW, high=20
    ),
    "min_monthly_income": SettingField("Smallest monthly income", "money", BORROW),
    "lender_cap_per_borrower": SettingField(
        "Most one lender can lend to one borrower", "money", LEND
    ),
    "lender_cap_total": SettingField("Most one lender can lend in total", "money", LEND),
    "min_pledge": SettingField("Smallest pledge", "money", LEND),
    "lend_request_days": SettingField("Days a lend request stays open", "whole", LEND),
    "min_loan_amount": SettingField("Smallest loan", "money", LOAN),
    "min_term_months": SettingField("Shortest loan in months", "whole", LOAN),
    "max_term_months": SettingField("Longest loan in months", "whole", LOAN),
    "platform_fee_pct": SettingField("Platform fee", "percent", LOAN, low=0),
    "listing_days": SettingField("Days a loan stays listed", "whole", LOAN),
    "signing_days": SettingField("Days to sign the agreement", "whole", LOAN),
    "funding_days": SettingField("Days to pay the fee, and then to send the money", "whole", LOAN),
    "repay_reminder_days": SettingField(
        "Days before the due date to remind the borrower", "whole", LOAN, high=20
    ),
    # The platform never holds money for longer than one day.
    "escrow_max_days": SettingField(
        "Most days money may stay in escrow (never more than 1)", "whole", LOAN, high=1
    ),
    "late_reminder_days": SettingField(
        "Days between two reminders to a late borrower", "whole", LOAN, high=90
    ),
    "late_group_days": SettingField("Days late in the first group for staff", "whole", LOAN),
    "default_after_days_late": SettingField("Days late before default", "whole", LOAN),
    "max_burden_pct": SettingField(
        "Decline when instalments take more of the income than", "percent", DECISION
    ),
    "review_burden_pct": SettingField(
        "Ask staff when instalments take more of the income than", "percent", DECISION
    ),
    "approve_at_points": SettingField("Points needed to approve", "whole", DECISION, high=100),
    "review_at_points": SettingField("Points needed for a review", "whole", DECISION, high=100),
    "max_active_rules": SettingField(
        "Most active decision rules (never more than 25)", "whole", DECISION, high=25
    ),
    "decision_valid_days": SettingField("Days a decision stays valid", "whole", DECISION),
    "borrow_approval_mode": SettingField("Borrow requests", "mode", STAFF),
    "lend_approval_mode": SettingField("Lend requests", "mode", STAFF),
    "auto_approve_borrow_up_to": SettingField(
        "Largest borrow request approved without staff", "money", STAFF
    ),
    "auto_approve_lend_up_to": SettingField(
        "Largest lend request approved without staff", "money", STAFF
    ),
    "complaint_days": SettingField("Days to answer a complaint", "whole", CARE, high=90),
    "outbox_stuck_minutes": SettingField(
        "Minutes before a change that waits for Mifos counts as stuck", "whole", CARE, high=1440
    ),
}

SCENARIO_FIELDS = {
    "label": SettingField("Name shown to people", "text"),
    "max_rate_pct": SettingField("Highest yearly interest rate", "percent"),
    "min_bureau_score": SettingField("Lowest credit score", "whole", high=960),
    **{
        f"rate_by_grade.{grade}": SettingField(f"Yearly rate for grade {grade}", "percent")
        for grade in GRADES
    },
}

# Shown, but not changed on the settings page.
FIXED = {"currency", "label"}

# (smaller, larger): the first may never be above the second.
ORDER = [
    ("min_term_months", "max_term_months"),
    ("min_loan_amount", "borrower_cap_other"),
    ("borrower_cap_other", "borrower_cap_with_salary_or_business_account"),
    ("late_group_days", "default_after_days_late"),
    ("min_pledge", "lender_cap_per_borrower"),
    ("lender_cap_per_borrower", "lender_cap_total"),
    ("review_burden_pct", "max_burden_pct"),
    ("review_at_points", "approve_at_points"),
]

LEGAL_SCENARIO = "LEGAL_CAP"
LEGAL_MAX_RATE_PCT = 10  # Civil Code, a year. Only the other scenario may go above it.
