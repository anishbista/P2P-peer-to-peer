# Roles and access

**Status:** Done
**Last updated:** 2026-12-23
**Used by:** Admin (gives roles); everyone (has them)
**Where:** Staff web portal, "Staff" in the menu, and "Change roles" on a user's page

## What it does

A role says what a person may do. Borrowers and lenders use only the mobile app. Staff use only the web portal. Neither can sign in on the other side.

## How to use it

**Add a staff member**
1. Sign in to the portal as an Admin and open "Staff".
2. Click "Add staff". Enter a username, a password, and tick the roles.

**Change a staff member's roles:** open "Staff" and click "Change roles" beside the name.

**Change a borrower's or lender's roles:** open the user's page and click "Change roles". This button appears after the user is approved.

## The rules

- One user can be Borrower and Lender at the same time. Everyone gets both roles when staff approve them, and an Admin can take one away. Nobody can lend to their own loan.
| Role | What they can open today |
| --- | --- |
| Borrower, Lender | The mobile app. An approved user gets both |
| Reviewer | Users: check, approve, reject, edit, delete. [Requests](14-requests-waiting.md): approve, ask, decline. [Late loans](20-late-loans.md): ask for a write-off, or approve one that someone else asked for. [Dashboard](21-dashboard-and-daily-check.md). [Complaints](22-complaints.md): answer |
| Auditor | The audit log, to read only |
| Admin | Everything: users, requests, Mifos, credit rules, settings, audit log, staff, bank balances, demo tools |
| Finance | Mifos: the connection and the changes waiting for it. [Escrow](18-funding-and-payout.md): transfers and refunds. [Late loans](20-late-loans.md), dashboard and complaints, as the Reviewer. [Daily check and downloads](21-dashboard-and-daily-check.md) |

- Staff without a role can sign in, but see no pages.
- Staff cannot get Borrower or Lender. App users cannot get a staff role.
- Nobody can change their own roles.
- An account made with `createsuperuser` always counts as Admin. Only these accounts see "All records" (Django admin).

## What happens behind the scenes

Each role is a group in Django. Every page checks the role again when it opens, so knowing the address is not enough. The mobile API refuses staff accounts, even if a staff login name is a phone number. Every role change is written in the audit log. The app shows "Borrow" only to borrowers and "Lend" only to lenders, and the server checks it again.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Roles and checks | Real |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "No access" | Your role cannot open this page | Ask an Admin |
| "There are no pages for your role yet." | You have no role | Ask an Admin |
| "You cannot change your own roles." | Safety rule | Ask another Admin |
| "Please enter the correct username and password for a staff account." | Wrong password, or an app user tried the portal | App users use the mobile app |

## Try it with a demo person

The [demo people](11-demo-tools.md) are borrowers or lenders, never staff. To see roles at work, add a staff member with the Auditor role, sign in as them, and see that only "Audit log" is in the menu.

## For developers

- Code: `backend/core/services.py` (roles, `PAGE_ROLES`), `backend/portal/views.py` (`page_for`), `backend/core/api/permissions.py`
- Tests: `backend/core/tests/test_roles.py`, `backend/core/tests/test_api_basics.py`
- Settings used: none

## Changes

- 2026-12-23: Reviewer can open the Requests page (step 7).
- 2026-12-23: Admin can open the Demo tools page (step 4).
- 2026-12-24: The dashboard is the first page of Reviewer and Finance. Both can answer complaints, and Finance can open the daily check (step 13).
- 2026-12-24: Reviewer and Finance can open the Late loans page (step 12).
- 2026-12-24: Finance can open the Escrow page (step 10).
- 2026-12-23: Finance can open the Mifos page (step 2).
- 2026-12-23: Built in step 1.
