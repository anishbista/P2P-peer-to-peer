# User approval

**Status:** Done
**Last updated:** 2026-12-23
**Used by:** Reviewer and Admin (staff)
**Where:** Staff web portal at `/portal/`

## What it does

After a user submits their KYC application, a staff member reviews it and either approves or rejects it. Approved users can then create a password and start using the lending features. Rejected users see the reason in the app and can correct their application and resubmit.

## How to use it

**To approve a user:**
1. Sign in at `http://localhost:8000/portal/`.
2. Open "Users" in the menu. Use the status filter or search to find submitted applications.
3. Click on a user's name to open their detail page.
4. Check their personal details, NID, face photo, income, and TDS certificate (each section is shown; click a photo to see it full size).
5. Click Approve. A message confirms the action. The user can now create a password in the app, and gets the Borrower and Lender roles.

**To reject a user:**
1. Open the user's detail page.
2. Click "Reject…", enter a reason (required), and click "Reject application".
3. The reason is shown to the user in the app. They can correct their details and resubmit.

**To add a user manually** (when the staff member creates the account):
1. Click "Add user" on the user list page.
2. Enter the mobile number and personal details.
3. The user signs into the app with an OTP and completes the remaining steps (photos, face scan, income, TDS, submit).

**To deactivate or reactivate:**
1. Open the user's detail page.
2. Click Deactivate. The user is immediately signed out and cannot log in until reactivated.

**To delete a user:**
1. Open the user's detail page.
2. Click "Delete user". A confirmation page appears. Deleting removes the user, all their details, and all uploaded photos permanently.

## The rules

- Only a `submitted` application can be approved or rejected.
- Rejecting requires a reason. The user will see it.
- Only staff with the Reviewer or Admin role can open these pages. See [Roles and access](04-roles-and-access.md).
- KYC photos are served only to signed-in staff and are never cached.
- Editing personal, NID, income, or TDS data follows the same checks as the mobile app (age, PAN, amounts). NID and TDS data can be edited only after the user has uploaded the photo.
- Mobile number edits: the new number must not belong to another user.
- Deactivating signs the user out immediately (their session token is deleted).
- Deleting removes everything: user, details, all photos. In Mifos the name and phone are wiped, though its own history keeps them. This cannot be undone. A user with a [borrow or lend request](13-borrow-and-lend-requests.md) or a credit decision cannot be deleted, only deactivated.

## What happens behind the scenes

When a staff member approves an application, the system sets the application status to `approved` and records who reviewed it and when. When rejected, the status becomes `rejected` and the reason is stored. Each decision and each change to a user is written in the [audit log](06-audit-log.md). The user sees the new status when they open the app or tap "Check again". Approval also creates a [customer in Mifos](09-mifos-customers.md), our banking software.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Review decision | Real |
| Telling the user | They see it in the app when they look. No message is sent |
| Mifos customer creation | Real or mock, see [Mifos customers](09-mifos-customers.md) |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "This application's status has already changed." | Another staff member approved or rejected at the same moment | Refresh the page |
| "Enter a reason. The user will see it." | Tried to reject without a reason | Type a reason |
| Any edit form error | Invalid data (bad age, bad PAN, etc.) | Correct the value shown |

## Try it with a demo person

The [demo people](11-demo-tools.md) are approved already. To approve someone yourself:

1. Register a user in the mobile app and submit the KYC.
2. Open the portal at `http://localhost:8000/portal/` as a staff user.
3. Find the user in the list (status: submitted).
4. Open the detail page and click Approve.
5. Back in the app, the user is prompted to create a password.

## For developers

- Code (backend): [backend/registration/services.py](../../backend/registration/services.py) — `approve()`, `reject()`, `reopen()`
- Code (backend): [backend/portal/](../../backend/portal/) — views, forms, services, templates
- Tests (backend): [backend/registration/tests/test_review.py](../../backend/registration/tests/test_review.py)
- Tests (backend): [backend/portal/tests/](../../backend/portal/tests/)
- Settings used: none specific to approval

## Changes

- 2026-12-23 (step 5): A user with a credit decision cannot be deleted.
- 2026-12-23 (step 3): Approval creates a Mifos customer, and deleting closes it.
- 2026-12-23 (step 1): Approval gives both app roles, needs the Reviewer or Admin role, and is logged. Corrected mistakes on this page.
- 2026-12-23: Feature documented in step 0.
