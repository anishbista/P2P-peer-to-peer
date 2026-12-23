# Changelog

Newest change first.

## 2026-12-23

- **Step 1:** Moved the database from SQLite to PostgreSQL.
- **Step 1:** Added six roles. Staff work only on the web, borrowers and lenders only in the app.
- **Step 1:** Added the settings page with the scenario switch, and an audit log nobody can change.
- **Step 1:** One error format in the API, safe repeats with `Idempotency-Key`, and a fuller API reference.
- **Step 1:** "Demo" on every web page and app screen. New command `docs_check`.
- **Step 1:** Corrected mistakes in the step 0 pages: login messages, new-phone steps, `env.example`, the welcome page, and test counts.
- **Step 0:** Wrote `docs/CURRENT_STATE.md`, `docs/README.md`, `docs/CHANGELOG.md`. Added feature pages for onboarding, user approval, and account login. Marked step 0 done in `docs/BUILD_STEPS.md`. No application code changed.
- **Before step 0:** Registration (KYC onboarding), user approval portal, and password login were built and all 108 backend tests and 31 mobile tests pass.
