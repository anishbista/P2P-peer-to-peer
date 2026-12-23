# Changelog

Newest change first.

## 2026-12-23

- **Step 3:** Approving a user creates a customer in Mifos. The user's page shows the number.
- **Step 3:** Mifos follows changes of name and phone. Deleting a user wipes both there and closes the customer.
- **Step 3:** New command `create_mifos_customers` for users approved earlier.
- **Step 2:** Mifos 1.16.1 runs in Docker, with its web app. `MIFOS_MODE` chooses the real one or a mock; the mock is the default.
- **Step 2:** New commands: `setup_mifos` (one-time setup, safe to repeat) and `send_outbox` (sends waiting changes).
- **Step 2:** Added the outbox: changes for Mifos wait safely while it is down and arrive once.
- **Step 2:** Added the "Mifos status" page. Finance now has a page.
- **Step 2:** The loan limits and highest rate in Mifos follow our settings.
- **Step 1:** Moved the database from SQLite to PostgreSQL.
- **Step 1:** Added six roles. Staff work only on the web, borrowers and lenders only in the app.
- **Step 1:** Added the settings page with the scenario switch, and an audit log nobody can change.
- **Step 1:** One error format in the API, safe repeats with `Idempotency-Key`, and a fuller API reference.
- **Step 1:** "Demo" on every web page and app screen. New command `docs_check`.
- **Step 1:** Corrected mistakes in the step 0 pages: login messages, new-phone steps, `env.example`, the welcome page, and test counts.
- **Step 0:** Wrote `docs/CURRENT_STATE.md`, `docs/README.md`, `docs/CHANGELOG.md`. Added feature pages for onboarding, user approval, and account login. Marked step 0 done in `docs/BUILD_STEPS.md`. No application code changed.
- **Before step 0:** Registration (KYC onboarding), user approval portal, and password login were built and all 108 backend tests and 31 mobile tests pass.
