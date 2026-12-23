from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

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
    "database": 0xF3EC,
    "delete": 0xE1BB,
    "edit": 0xF00D,
    "error": 0xE238,
    "face": 0xF040,
    "group": 0xF0D9,
    "history": 0xE314,
    "hourglass": 0xE327,
    "lock": 0xE3B1,
    "logout": 0xE3B3,
    "manage_accounts": 0xE3C6,
    "person": 0xE497,
    "phone": 0xF290,
    "receipt": 0xF2EF,
    "refresh": 0xE514,
    "science": 0xE55A,
    "search": 0xE567,
    "tune": 0xE683,
    "verified": 0xF47D,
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
def audit_value(value):
    if value is None:
        return ""
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return ", ".join(map(str, value)) or "None" if isinstance(value, list) else value
