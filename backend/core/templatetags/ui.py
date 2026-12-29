from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from cde.engine import plain
from cde.engine import rupees as rupees_text
from core import bs_dates

register = template.Library()

# Material Icons code points; the same icons as the mobile app.
# After adding one, run backend/static/fonts/build.sh.
ICONS = {
    "add": 0xE047,
    "back": 0xE092,
    "badge": 0xEEB8,
    "bank": 0xE040,
    "block": 0xE0E1,
    "cancel": 0xE139,
    "check": 0xE159,
    "chevron": 0xE15F,
    "calendar": 0xF051F,
    "dashboard": 0xEFA1,
    "database": 0xF3EC,
    "delete": 0xE1BB,
    "download": 0xEFF2,
    "edit": 0xF00D,
    "error": 0xE238,
    "face": 0xF040,
    "fact_check": 0xF045,
    "feedback": 0xF04F,
    "group": 0xF0D9,
    "history": 0xE314,
    "hourglass": 0xE327,
    "lock": 0xE3B1,
    "logout": 0xE3B3,
    "manage_accounts": 0xE3C6,
    "menu": 0xE3DC,
    "palette": 0xF24F,
    "person": 0xE497,
    "phone": 0xF290,
    "receipt": 0xF2EF,
    "refresh": 0xE514,
    "rule": 0xE547,
    "science": 0xE55A,
    "search": 0xE567,
    "tune": 0xE683,
    "verified": 0xF47D,
    "wallet": 0xEE33,
    "work": 0xE6F4,
}

STATUS = {
    "in_progress": ("muted", "In progress"),
    "submitted": ("pending", "Waiting for review"),
    "approved": ("completed", "Approved"),
    "rejected": ("failed", "Rejected"),
    # Mifos: the connection, and changes in the outbox
    "connected": ("completed", "Connected"),
    "not_connected": ("failed", "Not connected"),
    "waiting": ("pending", "Waiting"),
    "sent": ("completed", "Sent"),
    "refused": ("failed", "Refused"),
    # Credit decisions: versions of the rules, one rule, and the answer
    "active": ("completed", "In use"),
    "old": ("muted", "Old"),
    "on": ("completed", "On"),
    "off": ("muted", "Off"),
    "passed": ("completed", "Passed"),
    "STOP": ("failed", "Failed: decline"),
    "REVIEW": ("pending", "Failed: ask staff"),
    "skipped": ("muted", "Skipped"),
    # Borrow and lend requests
    "request_SUBMITTED": ("muted", "Not finished"),
    "request_IN_REVIEW": ("pending", "Being checked"),
    "request_NEEDS_INFO": ("pending", "We have a question"),
    "request_LISTED": ("completed", "Approved"),
    "request_SIGNING": ("pending", "Ready to sign"),
    "request_FUNDING": ("pending", "Collecting the money"),
    "request_PAID_OUT": ("completed", "Paid out"),
    "request_DECLINED": ("failed", "Declined"),
    "request_CANCELLED": ("muted", "Cancelled"),
    "request_EXPIRED": ("muted", "Time is over"),
    "request_REFUNDED": ("failed", "Not paid out"),
    "request_OPEN": ("completed", "Open"),
    "request_USED_UP": ("completed", "Fully pledged"),
    # Pledges
    "pledge_ACTIVE": ("completed", "Promised"),
    "pledge_CANCELLED": ("muted", "Cancelled"),
    "pledge_RETURNED": ("muted", "Loan did not happen"),
    "pledge_LENT": ("completed", "Lent"),
    # Transfers
    "money_DUE": ("pending", "Waiting for the person"),
    "money_ASKED": ("pending", "Waiting for the bank"),
    "money_DONE": ("completed", "Done"),
    "money_FAILED": ("failed", "Failed"),
    "money_DROPPED": ("muted", "Not needed"),
    # Loans that run or ended
    "loan_ACTIVE": ("completed", "Running"),
    "loan_LATE": ("pending", "Late"),
    "loan_DEFAULTED": ("failed", "Defaulted"),
    "loan_WRITTEN_OFF": ("failed", "Written off"),
    "loan_CLOSED": ("completed", "Paid back"),
    "write_off_WAITING": ("pending", "Waiting for a second person"),
    "write_off_APPROVED": ("completed", "Approved"),
    "write_off_REJECTED": ("muted", "Not written off"),
    # Their instalments
    "instalment_PAID": ("completed", "Paid"),
    "instalment_UNDER_WAY": ("pending", "On its way"),
    "instalment_LATE": ("pending", "Late"),
    "instalment_OPEN": ("muted", "To pay"),
    "instalment_NOT_NEEDED": ("muted", "Not needed"),
    # The daily check
    "check_GOOD": ("completed", "All good"),
    "check_UNKNOWN": ("pending", "Could not compare everything"),
    "check_PROBLEM": ("failed", "Problem found"),
    # Complaints
    "complaint_OPEN": ("pending", "Waiting for an answer"),
    "complaint_ANSWERED": ("completed", "Answered"),
    # Agreements
    "signed": ("completed", "Signed"),
    "unsigned": ("pending", "Not signed yet"),
    "intact": ("completed", "Unchanged"),
    "changed": ("failed", "Changed or missing"),
    "not_made": ("muted", "Not made yet"),
    "result_APPROVE": ("completed", "Approve"),
    "result_REVIEW": ("pending", "Staff review"),
    "result_DECLINE": ("failed", "Decline"),
}


@register.simple_tag
def icon(name):
    glyph = mark_safe(f"&#x{ICONS[name]:x};")
    return format_html('<span class="icon" aria-hidden="true">{}</span>', glyph)


@register.simple_tag
def status_badge(status):
    css, label = STATUS[status]
    return format_html('<span class="badge badge-{}">{}</span>', css, label)


@register.simple_tag
def status_label(status):
    return STATUS[status][1]


@register.filter
def money_badge(status):
    return status_badge(f"money_{status}")


@register.filter
def result_badge(result):
    return status_badge(f"result_{result}")


@register.filter
def request_badge(status):
    """A borrow or lend request. The same words and colours as in the app: docs/DESIGN.md."""
    return status_badge(f"request_{status}")


@register.filter
def pledge_badge(status):
    return status_badge(f"pledge_{status}")


@register.filter
def loan_badge(status):
    return status_badge(f"loan_{status}")


@register.filter
def instalment_badge(state):
    return status_badge(f"instalment_{state}")


@register.filter
def write_off_badge(status):
    return status_badge(f"write_off_{status}")


@register.filter
def check_badge(result):
    return status_badge(f"check_{result}")


@register.filter
def complaint_badge(status):
    return status_badge(f"complaint_{status}")


@register.filter
def fact(value):
    """A fact as staff read it: 10.00 is 10, and nothing is "Unknown"."""
    if value is None:
        return "Unknown"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return plain(value)


@register.filter
def rupees(value):
    """An amount inside a sentence. Tables show paisa always: floatformat:"2g"."""
    return rupees_text(value)


@register.filter
def both_dates(day, language="en"):
    """A date in AD and BS, as in the app."""
    return bs_dates.both_dates(day, language)


@register.filter
def nepali_digits(value):
    return bs_dates.nepali_digits(value)


@register.simple_tag
def audit_value(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return ", ".join(map(str, value)) or "None" if isinstance(value, list) else value
