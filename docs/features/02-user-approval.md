# User approval

**Status:** Done
**Last updated:** 2026-12-23
**Used by:** Reviewer (staff)
**Where:** Staff web portal at `/portal/`

## What it does

After a user submits their KYC application, a staff member reviews it and either approves or rejects it. Approved users can then create a password and start using the lending features. Rejected users see the reason in the app and can correct their application and resubmit.

## How to use it

**To approve a user:**
1. Sign in at `http://localhost:8000/portal/`.
2. The user list opens. Use the status filter or search to find submitted applications.
3. Click on a user's name to open their detail page.
4. Check their personal details, NID, face photo, income, and TDS certificate (each section is shown; click "View photo" to see the images).
5. Click Approve. A message confirms the action. The user can now create a password in the app.

**To reject a user:**
1. Open the user's detail page.
2. Click Reject, enter a reason (required), and confirm.
3. The reason is shown to the user in the app. They can correct their details and resubmit.

**To add a user manually** (for users without a phone, or when the staff member creates the account):
1. Click "Add user" on the user list page.
2. Enter the mobile number and personal details.
3. The user signs into the app with an OTP and completes the remaining steps (photos, face scan, income, TDS, submit).

**To deactivate or reactivate:**
1. Open the user's detail page.
2. Click Deactivate. The user is immediately signed out and cannot log in until reactivated.

**To delete a user:**
1. Open the user's detail page.
2. Click Delete. A confirmation page appears. Deleting removes the user, all their details, and all uploaded photos permanently.

## The rules

- Only a `submitted` application can be approved or rejected.
- Rejecting requires a reason. The user will see it.
- Only staff accounts (marked `is_staff` in Django) can access the portal.
- KYC photos are served only to signed-in staff and are never cached.
- Editing personal, NID, income, or TDS data follows the same checks as the mobile app (age, PAN, amounts). NID and TDS data can be edited only after the user has uploaded the photo.
- Mobile number edits: the new number must not belong to another user.
- Deactivating signs the user out immediately (their session token is deleted).
- Deleting removes everything: user, details, all photos. This cannot be undone. (Step 1 restricts deletion for users who have lending records.)

## What happens behind the scenes

When a staff member approves an application, the system sets the application status to `approved` and records who reviewed it and when. When rejected, the status becomes `rejected` and the reason is stored. The user's app polls the registration API and shows the new status. No other systems are notified yet — Mifos integration is added in step 3.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Review decision | Real |
| Notification to user | Shown in the app via the registration API (real) |
| Mifos customer creation | Not yet built (step 3) |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "This application's status has already changed." | Another staff member approved or rejected at the same moment | Refresh the page |
| "Enter a reason. The user will see it." | Tried to reject without a reason | Type a reason |
| Any edit form error | Invalid data (bad age, bad PAN, etc.) | Correct the value shown |

## Try it with a demo person

There are no demo people seeded yet (step 4). To try it manually:

1. Register a user in the mobile app and submit the KYC.
2. Open the portal at `http://localhost:8000/portal/` as a staff user.
3. Find the user in the list (status: submitted).
4. Open the detail page and click Approve.
5. Back in the app, the user is prompted to create a password.

## For developers

- Code (backend): [backend/registration/services.py](backend/registration/services.py) — `approve()`, `reject()`, `reopen()`
- Code (backend): [backend/portal/](backend/portal/) — views, forms, services, templates
- Tests (backend): [backend/registration/tests/test_review.py](backend/registration/tests/test_review.py) — 3 tests
- Tests (backend): [backend/portal/tests/](backend/portal/tests/) — 29 tests covering views and Django admin
- Settings used: none specific to approval

## Changes

- 2026-12-23: Feature documented in step 0.
