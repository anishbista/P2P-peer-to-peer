# Audit log

**Status:** Done
**Last updated:** 2026-12-23
**Used by:** Auditor, Admin
**Where:** Staff web portal, "Audit log" in the menu

## What it does

The audit log is a list of who changed what, and when. Nobody can change or delete a line, not even an Admin.

## How to use it

1. Open "Audit log". The newest line is on top.
2. Search for a staff name, a setting, or a user such as "User 12". You find a user's number on their page, under "Number in audit log".
3. Use the list beside the search box to see only one kind of change.

## The rules

- These are logged:
  - **People:** every step of an application, users added, edited, deactivated or deleted, new staff, and roles.
  - **Loans:** every step of a borrow or lend request, each pledge, each signature, each loan, each transfer, and each [write-off](20-late-loans.md) with who asked and who decided.
  - **Platform:** settings, scenario switches, credit rules, each "Try again", each [daily check](21-dashboard-and-daily-check.md), money that stays in escrow too long, and everything done with the [Demo tools](11-demo-tools.md).
  - **Looking and taking:** each opening of an agreement or of a file a user added, and each download.
  - **Complaints:** that one was sent or answered, never the text.
- Changes in "All records" (Django admin) to users, applications and login locks are logged too.
- Settings, roles and statuses show the old and the new value.
- For personal details only the **names** of the changed fields are kept, not the values. A line can never be removed, so a phone or ID number would stay there even after the user is deleted.
- The reason for a rejection, and every reason or question on a [request](14-requests-waiting.md), is kept as it was typed. Do not write personal details in it.

## What happens behind the scenes

The line is saved together with the change: both happen, or neither. The database itself refuses to change or delete a line. Only someone who controls the database server could get around that.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Audit log | Real |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "No access" | You are not an Auditor or Admin | Ask an Admin |
| "Nothing found." | No line matches the search | Search for less, or choose "All changes" |

## Try it with a demo person

Approve a user, then open the audit log. Two new lines show the status change and the two new roles, with your name.

## For developers

- Code: `backend/core/services.py` (`record`), `backend/core/migrations/0002_protect_audit_log.py`, `backend/core/admin.py` (`AuditedAdmin`)
- Tests: `backend/core/tests/test_audit.py`, `backend/portal/tests/test_audit.py`

## Changes

- 2026-12-24: Also logs pledges, signatures, transfers, loans, write-offs, daily checks, downloads and complaints (steps 8 to 13).
- 2026-12-23: Also logs staff decisions on requests and who opens a file (step 7).
- 2026-12-23: Also logs the demo tools (step 4).
- 2026-12-23: Also logs "Try again" on the Mifos page (step 2).
- 2026-12-23: Built in step 1.
