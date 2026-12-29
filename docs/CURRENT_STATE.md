# Current state

> Written in build step 0, updated in step 14 (2026-12-24). Describes what the code does today.

## How to run the project

**Requirements:** Docker, Python 3.12+, uv, Pango (for the agreement PDF; Linux usually has it), Flutter, an Android phone connected by USB (or the emulator as a fallback).

**Start the backend:**
```
docker compose -f infra/docker-compose.yml up -d --wait   # the database
cd backend
uv run python manage.py migrate     # first time, and after each update
uv run python manage.py runserver   # http://localhost:8000
```

Useful addresses once it is running:
- API documentation: http://localhost:8000/api/docs/
- Staff portal: http://localhost:8000/portal/
- Django admin: http://localhost:8000/admin/
- Welcome page: http://localhost:8000/
- Health check: http://localhost:8000/api/health/

Create a staff account with `uv run python manage.py createsuperuser`.

**Start Mifos** (only when you want the real one; the mock is the default): see [Mifos connection](features/08-mifos.md).

**Start the mobile app on the phone:**
```
~/Android/Sdk/platform-tools/adb devices        # find the device id
adb reverse tcp:8000 tcp:8000                   # so the phone can reach the laptop
cd mobile && flutter run -d <id> --dart-define=API_BASE_URL=http://localhost:8000
```

**Run the emulator** (fallback only, when no phone is listed):
```
~/Android/Sdk/emulator/emulator -avd p2p_test  # PIN 1111
cd mobile && flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000
```

## How to run the tests

```
# Backend (the database must be running)
cd backend && uv run pytest

# Single file while iterating
cd backend && uv run pytest registration/tests/test_services.py

# Lint
cd backend && uv run ruff check .

# Mobile
cd mobile && flutter test

# Mobile lint
cd mobile && flutter analyze
```

**Test results as of 2026-12-24 (step 14), on PostgreSQL, with Mifos stopped:**
- Backend: **809 passed, 0 failed**
- Mobile: **120 passed, 0 failed**
- Lint: clean on both sides
- Device test on the phone (the whole sign-up): **passed** in step 4, not run again since. Keep the phone unlocked while it runs, or it fails.

## Django apps

| App | What it does | Tables |
| --- | --- | --- |
| `registration` | KYC onboarding: OTP, personal details, NID, face, income, TDS, submit, review | `OtpRequest`, `Application`, `PersonalDetail`, `NidDocument`, `FaceCheck`, `IncomeDetail`, `TdsCertificate` |
| `accounts` | Password login for approved users; brute-force guard | `LoginGuard` |
| `portal` | Staff web pages: users, requests, Mifos, credit rules, settings, audit log, staff accounts, demo tools | (no extra tables; uses `registration` models) |
| `integrations` | Mifos (real and mock), the outbox, the outside services (mocks), consents | `OutboxItem`, `MifosCustomer`, `Consent`, `ServiceCall`, `MockMifosRecord`, `MockPerson`, `MockFailure`, `MockPayment` |
| `cde` | Credit decisions: 25 rules in versions, facts, saved decisions | `RuleSet`, `Rule`, `Decision` |
| `los` | Borrow and lend requests, their checks and history, staff decisions, questions and files | `BorrowRequest`, `LendRequest`, `StatusChange`, `Question`, `RequestDocument` |
| `market` | Listings of approved loans, and pledges | `Listing`, `Pledge` |
| `agreements` | The agreement PDF of a full loan, signatures, reminders | `Agreement`, `Signature` |
| `money` | Fee, shares, payout, refunds, repayments and dividing them, bank messages, who owns what of a loan | `MoneyMove`, `BankMessage`, `LenderShare`, `Repayment`, `LenderPart` |
| `loans` | Loans that run, and the copy of their payment table | `Loan`, `Instalment` |
| `recovery` | Late loans: reminders, write-off by two people, losses of lenders | `WriteOff`, `LossRecord` |
| `reports` | Dashboard, daily check, public figures, CSV files | `DailyCheck`, `MonthlyFigure` |
| `payment_accounts` | The bank account of each user, asked for at the first payment | `PaymentAccount` |
| `complaints` | Complaints of users, and the answers | `Complaint` |
| `notify` | Messages in the app | `Notification` |
| `demo` | Demo people, demo clock, failures on purpose, reset | (none of its own) |
| `core` | Settings, roles, audit log, API basics, today's date (`clock.py`), welcome page, health check, shared template tags | `PlatformSetting`, `AuditLog`, `IdempotencyRecord`, `DemoClock` |

The `User` model is Django's built-in `auth.User`. Phone number is stored as `username` (format `+977XXXXXXXXXX`). Tokens are DRF `authtoken.Token`.

## Database

PostgreSQL 18, started by `infra/docker-compose.yml`. It uses port **5433**, so it does not clash with a PostgreSQL already on the computer (5432). `migrate` also loads missing settings, the six roles and the first version of the credit rules. The old `backend/db.sqlite3` is no longer used; its two accounts were copied over.

Mifos has its own PostgreSQL in `infra/docker-compose.mifos.yml`. Our code never opens that database.

## API paths

All under `http://localhost:8000/`:

| Path | Method | Auth | What it does |
| --- | --- | --- | --- |
| `api/health/` | GET | None | Health check |
| `api/settings/` | GET | None | Limits in force and the active scenario |
| `api/registration/otp/request/` | POST | None | Send OTP to a phone |
| `api/registration/otp/verify/` | POST | None | Verify OTP, return token + application state |
| `api/registration/` | GET | Token | Current step and saved data |
| `api/registration/personal/` | PUT | Token | Save personal details |
| `api/registration/nid/` | POST | Token | Upload NID front image |
| `api/registration/nid/confirm/` | PUT | Token | Confirm extracted NID data |
| `api/registration/face/` | POST | Token | Upload selfie |
| `api/registration/income/` | PUT | Token | Save income details |
| `api/registration/tds/` | POST | Token | Upload TDS certificate |
| `api/registration/tds/confirm/` | PUT | Token | Confirm extracted TDS data |
| `api/registration/tds/skip/` | POST | Token | Skip TDS step |
| `api/registration/submit/` | POST | Token | Submit the application |
| `api/registration/reopen/` | POST | Token | Reopen a rejected application |
| `api/registration/biometric/` | PUT | Token | Save biometric preference |
| `api/auth/login/` | POST | None | Password login, returns token |
| `api/auth/password/` | POST | Token | Create or change password |
| `api/auth/password/forgot/` | POST | None | Send OTP for password reset |
| `api/auth/password/reset/` | POST | None | Reset password with OTP |
| `api/borrow-requests/` | GET, POST | Token | My borrow requests; ask to borrow |
| `api/borrow-requests/limits/` | GET | Token | What I may ask for |
| `api/borrow-requests/my-limit/` | GET, POST | Token | My score and borrowing limit; check it (needs consent) |
| `api/borrow-requests/preview/` | POST | Token | What a loan would cost |
| `api/borrow-requests/<id>/` | GET | Token | One request, with grade and reasons |
| `api/borrow-requests/<id>/cancel/`, `.../retry/` | POST | Token | Cancel; finish checks that got no answer |
| `api/lend-requests/`, `limits/`, `<id>/`, `<id>/cancel/`, `<id>/retry/` | as above | Token | The same for lending |
| `api/borrow-requests/<id>/answer/`, `api/lend-requests/<id>/answer/` | POST | Token | Answer a question from staff, with up to 3 files |
| `api/listings/`, `api/listings/<id>/` | GET | Token | Loans open for lenders, with a filter; one loan and what I may pledge |
| `api/listings/<id>/pledges/` | POST | Token | Pledge |
| `api/lend-requests/<id>/matches/` | GET | Token | Loans that fit a lend request |
| `api/pledges/`, `api/pledges/<id>/`, `.../cancel/` | GET, POST | Token | My pledges; cancel one |
| `api/agreements/<id>/`, `.../file/` | GET | Token | The agreement as its signer sees it; the PDF |
| `api/agreements/<id>/code/`, `.../sign/` | POST | Token | Send a signing code; sign |
| `api/borrow-requests/<id>/pay-fee/`, `api/pledges/<id>/pay/` | POST | Token | Pay the platform fee; send my share |
| `api/loans/`, `api/loans/<id>/` | GET | Token | My loans, with every instalment and payment |
| `api/loans/<id>/pay/` | POST | Token | Pay the next instalment |
| `api/loans/<id>/payoff/` | GET, POST | Token | What closing the loan costs today; pay it |
| `api/lender/portfolio/`, `.../<pledge id>/` | GET | Token | What I lent and what came back; one loan of it |
| `api/payment-account/` | GET, POST | Token | My bank account and the banks to choose from; add or replace it |
| `api/complaints/`, `api/complaints/<id>/` | GET, POST | Token | My complaints; send one |
| `api/platform-figures/` | GET | None | Late loans and losses of the whole platform |
| `api/notifications/`, `api/notifications/read/` | GET, POST | Token | My messages; mark them as read |
| `api/schema/` | GET | None | OpenAPI schema (YAML) |
| `api/docs/` | GET | None | Swagger UI |

## Staff web pages

All under `/portal/`. Every page needs a staff account with the right role: see [Roles and access](features/04-roles-and-access.md).

| Path | What it shows |
| --- | --- |
| `portal/login/` | Login form |
| `portal/` | List of all users with search and status filter |
| `portal/users/add/` | Add a user (phone + personal details) |
| `portal/users/<id>/` | User detail: all KYC sections and photos |
| `portal/users/<id>/edit/<section>/` | Edit one section (personal, nid, income, tds, phone) |
| `portal/users/<id>/photo/<kind>/` | Serve one KYC photo to staff (never cached) |
| `portal/users/<id>/approve/` | Approve a submitted application |
| `portal/users/<id>/reject/` | Reject with a reason |
| `portal/users/<id>/active/` | Activate or deactivate |
| `portal/users/<id>/delete/` | Delete user (confirms first) |
| `portal/users/<id>/roles/` | Take away or give back Borrower and Lender |
| `portal/home/` | Sends each person to their first page |
| `portal/requests/` | Borrow and lend requests that wait for staff, or for the user |
| `portal/requests/<kind>/<id>/` (`approve/`, `ask/`, `decline/`, `again/`) | One request with all its checks, and the decision |
| `portal/agreements/<id>/` | The agreement PDF (never cached, every opening is logged) |
| `portal/requests/files/<id>/` | One file a user added (never cached, every opening is logged) |
| `portal/staff/`, `staff/add/`, `staff/<id>/roles/` | Staff accounts and their roles |
| `portal/rules/`, `rules/versions/<n>/` | The credit rules, and old versions (Admin) |
| `portal/rules/change/<code>/`, `rules/requests/<id>/` (`approve/`, `reject/`) | Ask for a change; another Admin decides |
| `portal/rules/try/` | Try a person |
| `portal/settings/`, `settings/scenario/` | All limits, and the scenario switch |
| `portal/audit/` | Audit log |
| `portal/balances/`, `balances/all/`, `balances/<id>/` | Bank balances (Admin, only in the demo) |
| `portal/demo/`, `demo/maya/`, `demo/lenders/`, `demo/clock/`, `demo/failures/`, `demo/reset/` | Demo tools (Admin) |
| `portal/escrow/`, `escrow/<id>/retry/` | Both escrow balances, all transfers, money that did not reach its person (Finance) |
| `portal/late/`, `late/<loan id>/` (`ask/`, `<write-off>/approve/`, `<write-off>/reject/`) | Late loans in groups; one loan, and its write-off (Reviewer, Finance) |
| `portal/search/` | Users, requests and loans with this name or number (each part only for its role) |
| `portal/dashboard/` | All loans together (Reviewer, Finance) |
| `portal/check/`, `check/run/` | The daily check (Finance) |
| `portal/complaints/`, `complaints/<id>/`, `.../answer/` | Complaints (Reviewer, Finance) |
| `portal/export/<loans, transfers or audit>/` | A CSV file (POST) |
| `portal/mifos/`, `mifos/outbox/<id>/retry/` | Mifos status, changes not sent yet, "Try again" |

Outside the portal, `/` is a public welcome page with a link to the staff login.

**Web pages for borrowers or lenders:** none exist yet. The portal is staff-only, and the welcome page has no user features. Any borrower/lender features will be mobile-only, as the design requires.

## Mobile screens

Feature: `registration`

| Screen | File |
| --- | --- |
| Language picker | `registration/presentation/language_screen.dart` |
| Sign-in (phone + OTP) | `registration/presentation/sign_in_screen.dart` |
| Registration flow (step container) | `registration/presentation/registration_flow_screen.dart` |
| Personal details step | `registration/presentation/steps/personal_step.dart` |
| NID upload step | `registration/presentation/steps/nid_upload_step.dart` |
| NID confirm step | `registration/presentation/steps/nid_confirm_step.dart` |
| Face scan step, and the dark page with the camera | `registration/presentation/steps/face_step.dart`, `face_scan.dart` |
| Income step | `registration/presentation/steps/income_step.dart` |
| TDS step | `registration/presentation/steps/tds_step.dart` |
| Review and submit step | `registration/presentation/steps/review_step.dart` |
| Biometric step | `registration/presentation/steps/biometric_step.dart` |
| Application status | `registration/presentation/status_screen.dart` |

Feature: `account`

| Screen | File |
| --- | --- |
| Login (password or fingerprint) | `account/presentation/login_screen.dart` |
| Create / change password | `account/presentation/password_screen.dart` |
| Profile (a tab of the home screen) | `account/presentation/profile_tab.dart` |

Feature: `home`

| Screen | File |
| --- | --- |
| The tabs and the bar at the bottom | `home/presentation/home_shell.dart`, `home_bar.dart` |
| Home screen: greeting, then the borrower's or the lender's part | `home/presentation/home_tab.dart`, `borrow_home.dart`, `lend_home.dart` |

Feature: `requests`

| Screen | File |
| --- | --- |
| Check my limit: the result, and the consent | `requests/presentation/limit_card.dart`, `limit_screen.dart` |
| Borrow: form and cost | `requests/presentation/borrow_screen.dart` |
| Lend | `requests/presentation/lend_screen.dart` |
| My requests | `requests/presentation/my_requests_screen.dart` |
| One request | `requests/presentation/request_screen.dart` |

Its answer form is in `requests/presentation/answer_form.dart`.

Feature: `market`

| Screen | File |
| --- | --- |
| Find loans, and loans that fit a lend request | `market/presentation/browse_screen.dart` |
| One loan, and the pledge | `market/presentation/listing_screen.dart` |
| My pledges, and one pledge | `market/presentation/pledges_screen.dart` |

Feature: `agreements`

| Screen | File |
| --- | --- |
| Read and sign, who has signed, the PDF | `agreements/presentation/agreement_screen.dart` |

Feature: `money` has no page of its own: `money/presentation/payment_card.dart` is on the pages of a request and a pledge.

Feature: `loans`

| Screen | File |
| --- | --- |
| My loans, and one loan with "Pay now" | `loans/presentation/loans_screen.dart` |
| My earnings, and one loan of a lender | `loans/presentation/portfolio_screen.dart` |

Feature: `complaints`

| Screen | File |
| --- | --- |
| Complaints, one complaint, send one | `complaints/presentation/complaints_screen.dart` |

Feature: `figures`

| Screen | File |
| --- | --- |
| How our loans are doing (also before signing in) | `figures/presentation/figures_screen.dart` |

Feature: `messages`

| Screen | File |
| --- | --- |
| Messages | `messages/presentation/messages_screen.dart` |

Feature: `health`

| Screen | File |
| --- | --- |
| Server status, from the first setup. The app never opens it; only its test does | `health/presentation/home_screen.dart` |

Every screen has the "Demo" line on top (`core/widgets/demo_strip.dart`).

## What "approval" covers today

There are three approvals: new users, borrow requests and lend requests.

**New users.** When a user submits their KYC application, a staff member opens it in the portal and chooses Approve or Reject.

- Approved users can then create a password and log in with it. They get the Borrower and Lender roles, and a [customer in Mifos](features/09-mifos-customers.md).
- Rejected users see the reason in the app and can reopen and resubmit.

**[Borrow and lend requests](features/13-borrow-and-lend-requests.md).** Most are decided without staff. The others wait on the [Requests page](features/14-requests-waiting.md) of the portal (step 7).

## Where the code differs from docs/ARCHITECTURE.md

The first section of `ARCHITECTURE.md` lists the agreed differences. No new discrepancies were found during this survey.

| Topic | Architecture.md says | This repo | Note |
| --- | --- | --- | --- |
| Sign-up / ID check | `accounts` app | `registration` app | Agreed difference, listed in architecture |
| User approval | `accounts` | `registration/services.py`, pages in `portal` | Agreed |
| Staff pages | `console` app | `portal` app | Agreed |
| API prefix | `/api/v1/` | `/api/` | Agreed |
| Error format | `code`, `message`, `field` | `code`, `detail`, `field` | Agreed |
| Flutter network | Dio | `http` via `core/api/api_client.dart` | Agreed |
| Database | PostgreSQL | PostgreSQL | Same since step 1 |
| Mock location | `integrations` | `integrations/outside/`; card reading and face check in `registration/providers.py` | Agreed |
| App state | Riverpod | Riverpod (matches) | No discrepancy |

The date comes from `core.clock.today()`, which the demo clock can move.

## Mock services

The mock of Mifos is in `integrations/mifos/mock.py` and is used unless `MIFOS_MODE=live`.

The credit bureau, National ID, income, bank, wallet and SMS mocks are in `integrations/outside/mocks.py`: see [Outside services](features/10-outside-services.md). They work only while `OUTSIDE_MODE` is `mock`, which follows `DEBUG`.

The mocks for reading photos live in `registration/providers.py` and only work when `REGISTRATION_USE_MOCKS = True` (which follows `DEMO_SERVICES`).

| Service | Mock behaviour |
| --- | --- |
| SMS / OTP | Always sends code `123456`, for login and for signing; nothing is actually sent |
| NID OCR | Echoes the user's personal details with sample data |
| Liveness check | Always passes |
| TDS OCR | Derives plausible figures from the income step |

## Environment variables

All of them are listed in `env.example` (created in step 1). None is needed on your own computer. To change one, put it in a file named `.env` in the main folder of the project. Django reads that file when it starts (`backend/config/env.py`). A value typed before a command wins over the file, and the tests always use the mock of Mifos:

| Variable | Default | Purpose |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | insecure dev default | Django secret |
| `DJANGO_DEBUG` | `1` | Debug mode, and the mocks when `DEMO_SERVICES` is not set |
| `DEMO_SERVICES` | the same as `DJANGO_DEBUG` | The mocks and the Demo tools |
| `DJANGO_BEHIND_HTTPS` | `0` | `1` on a server where nginx speaks HTTPS |
| `DJANGO_STATIC_ROOT` | `backend/staticfiles` | Where `collectstatic` puts the styles of the portal |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,10.0.2.2` | Hosts Django serves |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | `p2p`, `p2p`, a development password | Database login |
| `POSTGRES_HOST`, `POSTGRES_PORT` | `127.0.0.1`, `5433` | Where the database is |
| `MIFOS_MODE` | `mock` | `mock` or `live` |
| `MIFOS_URL`, `MIFOS_TENANT`, `MIFOS_USER`, `MIFOS_PASSWORD` | the local Mifos and its test login | Where Mifos is |
| `MIFOS_VERIFY_TLS` | off in debug mode, else on | Check the certificate of Mifos |
| `MIFOS_DB_USER`, `MIFOS_DB_PASSWORD` | `mifos`, a development password | Login of the Mifos database |

`REGISTRATION_USE_MOCKS`, `OUTSIDE_MODE` and `DEMO_TOOLS` follow `DEMO_SERVICES`.
