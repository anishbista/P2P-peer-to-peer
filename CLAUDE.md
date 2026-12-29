# P2P (peer-to-peer) prototype

People in Nepal lend small amounts to other people through a mobile app. This is a **demo**: fake people, fake money, mock services. P2P lending has no licence in Nepal yet.

## The parts
- **Django** runs the P2P business: users, requests, decisions, listings, pledges, agreements, lender shares.
- **Mifos (Apache Fineract)** is the core banking system: the loan account, instalment schedule, interest, and the two escrow accounts. The mobile app talks only to our Django API, never to Mifos or any outside service.
- **CDE** is our credit decision engine: at most 25 active rules, mock data.
- **LOS** is our loan origination system, an app inside Django. It runs each borrow or lend request from the first tap until the borrower is paid. Requests go to staff **only when needed**.

Registration, login and user approval are **already built**. Extend them, do not rebuild them. The lending parts are built step by step from `docs/BUILD_STEPS.md`; its progress table says what exists.

## Read before you work
| When | Read |
| --- | --- |
| Registration, login, admin portal | `docs/SPEC.md` |
| A numbered build step | `docs/BUILD_STEPS.md`, that step only |
| Design, data, Mifos calls, API, screens | `docs/ARCHITECTURE.md` (its first section lists where this repo differs, and wins) |
| Borrow and lend requests, approvals, statuses | `docs/LOS.md` |
| Decisions or scores | `docs/CDE_RULES.md` and `seed/cde_rules.json` |
| Any UI work, web or mobile | `docs/DESIGN.md` |
| What already exists | `docs/CURRENT_STATE.md` (written in step 0) |
| The demo server | `docs/HOSTING.md` and `infra/server/` |

## Commands
Backend uses uv (Python deps in `backend/pyproject.toml`); always prefix with `uv run`.
- Start the database (needed by the server and the tests): `docker compose -f infra/docker-compose.yml up -d --wait`
- Mifos (optional: `MIFOS_MODE` is `mock` unless you set `live`): `docker compose -f infra/docker-compose.mifos.yml up -d --wait`, then `cd backend && MIFOS_MODE=live uv run python manage.py setup_mifos`. Stop it afterwards, it uses over 1 GB: same file, `stop`
- Send waiting changes to Mifos, talk to the mock bank, remind people, end what is over, and run the daily check: `cd backend && uv run python manage.py send_outbox --watch` (same `MIFOS_MODE` as the server). For users approved earlier: `create_mifos_customers`
- Demo people: `cd backend && uv run python manage.py load_demo` (adds who is missing; `--reset` is the same as "Reset demo" in the portal)
- Check that every app has a feature page: `cd backend && uv run python manage.py docs_check`
- Backend tests: `cd backend && uv run pytest path/to/test.py` (single files while iterating, full suite before commit)
- The tests always see the same date (`conftest.py`). For another one: `TEST_TODAY=2027-10-24 uv run pytest ...`
- Backend lint: `cd backend && uv run ruff check .`
- Migrations: `cd backend && uv run python manage.py makemigrations && uv run python manage.py migrate`
- Regenerate API schema: `cd backend && uv run python manage.py spectacular --file ../docs/openapi.yaml`
- Run web: `cd backend && uv run python manage.py runserver` → http://localhost:8000, API docs at /api/docs/, admin portal at /portal/, Django admin at /admin/ (staff account: `uv run python manage.py createsuperuser`)
- Mobile checks: `cd mobile && flutter analyze && flutter test`
- Phone (default for all device testing): `~/Android/Sdk/platform-tools/adb devices` to get its id, then `adb reverse tcp:8000 tcp:8000` so the phone reaches this computer's `runserver`, then `cd mobile && flutter run -d <id> --dart-define=API_BASE_URL=http://localhost:8000`
- Device test (needs `runserver`; adds a test user to the dev database, and removes the app from the phone when it ends, so install it again afterwards): `cd mobile && flutter drive -d <id> --dart-define=API_BASE_URL=http://localhost:8000 --driver=test_driver/integration_test.dart --target=integration_test/registration_test.dart`
- Emulator (fallback only): `~/Android/Sdk/emulator/emulator -avd p2p_test`, unlock with PIN `1111`. It reaches the server at the default API address, http://10.0.2.2:8000.

## Standing rules from the user (always apply, no need to be told again)
1. **Two looks, two layouts.** Users choose between Danphe and Blue (banknbox, the user's own company). Mobile and web share both looks from `docs/DESIGN.md`: colours, fonts, icons, badges, marks. A change of a look is made on both sides in the same task, and every new page must work in both. The page layout may differ: the app is made for a phone, the staff portal for a computer (sidebar, top bar, search).
2. **Mobile is for users, web is for admins.** Every user-facing feature goes in the Flutter app. Admin work (review, approve, reject, manage records) goes in the web portal. Do not build user pages on the web or admin screens in the app.
3. **Every model is registered in Django admin** (`<app>/admin.py`) in the same change that adds the model, with status fields read-only. `backend/portal/tests/test_django_admin.py` must cover it. Money records, decisions and the audit log are fully read-only there: no add, change or delete.
4. **Test mobile on the connected phone, not the emulator** (it saves memory; the phone is always plugged in by USB). Only use the emulator if no phone is listed by `adb devices`, and say so.

## Lending rules that must never break
1. **The platform never holds money.** Money sits only in the two escrow accounts, for one day at most.
2. **No money moves until every lender and the borrower have signed.** Before that, lenders only pledge.
3. **Mifos works out the schedule and interest.** Do not write your own interest formula. The only exception is the Mifos mock.
4. **Mifos allows one owner per loan.** Django keeps each lender's share and splits every repayment.
5. **Shares must add up exactly.** Split to the paisa and give leftover paisa to the largest remainders.
6. **Each money action runs once.** Give it a unique key. Repeating a request or a bank message changes nothing.
7. **Books follow money.** When the bank confirms, save it, then send it to Mifos through the outbox and retry until it works.
8. **Limits come from platform settings**, never from numbers in code. Start values: `seed/platform_settings.json`.
9. **Money records and decisions are never edited or deleted.** Fix a mistake with a new, opposite record. A user who has any lending record can be deactivated, not deleted.
10. **Lenders carry the loss.** Never write "guaranteed", "assured" or "safe return" anywhere.
11. **Never use caste, religion, ethnicity, gender, marital status or home district** in a decision.
12. Every mobile and web screen shows a small "Demo" label (one shared design, added to `docs/DESIGN.md` in step 1).

## Decisions (do not deviate without asking)
- **Database: PostgreSQL**, for Django and for Mifos (separate databases). Django's runs from `infra/docker-compose.yml` on port 5433.
- Business logic lives in `services.py` of each Django app. Template views, API views and background jobs all call services; never put logic in views, serializers, templates or widgets.
- Money: `DecimalField` in Django, string in JSON, `Decimal`-safe parsing in Flutter. Never float.
- Dates: ask `core.clock.today()`, never the computer. A new kind of user record must also be cleared in `demo/services.py: _forget_what_they_did`.
- Status changes (e.g. transaction/offer states) happen only through service functions, never by assigning `.status` directly. For lending, that function also checks the move is allowed and writes the audit log.
- API changes: update the serializer/view, regenerate `docs/openapi.yaml`, then update the Flutter models and repository.
- `docs/SPEC.md` is the source of truth for registration, login and the portal; `docs/LOS.md`, `docs/CDE_RULES.md` and `docs/ARCHITECTURE.md` are for lending. Read the right one before building a feature, and `docs/DESIGN.md` before any UI work (web or mobile).
- Reference feature: `registration` (mobile only: `backend/registration/` + `mobile/lib/features/registration/`). Copy its structure. For web pages copy `backend/portal/` (views, forms, templates). A new user page needs a way in from `features/home/` or `profile_tab.dart`; tests open it with `openFromHome`. A new staff page also goes into `portal/navigation.py`, or it is not in the sidebar.
- Domain errors carry a stable `code` (`registration/exceptions.py`); mobile translates codes in `error_text.dart`. A new code needs a string in both `mobile/lib/l10n/app_en.arb` and `app_ne.arb`, then `flutter gen-l10n`.
- Borrow and lend requests: change a status only with `los.services.move`. Messages to users go through `notify.services.tell`, in the same transaction. Files that users add open only through `portal/views.py: request_file`. In the app, show money with `core/format/money.dart` and dates with `bothDates` (AD and BS).
- Money: every transfer is a `MoneyMove` in `money/services.py`; only a message from the bank finishes it. A payment needs the person's `PaymentAccount` (`payment_accounts.services.needed_from`); the app asks for it in `before_payment.dart`, and a new way to pay is a new `kind` there. To stop a loan before the payout, move its request to `REFUNDED`: the money goes back by itself. Lock the borrow request before changing a move. A repayment is divided only by `money/split.py`, and a loan's status changes only through `loans.services.move`. A write-off goes only through `recovery.services.ask_write_off` and `approve_write_off`: two different people.
- Credit decisions: `cde/engine.py` stays pure (no database, clock or service). Rules change only through `cde.services.ask_change` and `approve_change`; decisions come only from `decide_for`.
- Reading photos (OCR) and liveness are mocked in `registration/providers.py`, only while `REGISTRATION_USE_MOCKS` is on (follows `DEMO_SERVICES`, which follows `DEBUG` when not set). All other outside services are in `integrations/outside/`. A check of a person needs a consent (`integrations.services.give_consent`). Dev OTP: `123456`.
- New outside services go in the `integrations` app: one interface, one mock, and later one live version, chosen by a setting. A mock gives the same answer for the same person every time, and can fail on purpose.
- Secrets stay in `.env` in the main folder; Django reads it at start (`config/env.py`), and a value typed before a command wins. List every variable, without its value, in `env.example` (no leading dot: `.env.*` is git-ignored and Claude may not read it). Never commit real personal data.
- Mobile signs in with a DRF token (`Authorization: Token ...`). KYC images are private: never serve `MEDIA_ROOT` or return image URLs in the API. The one exception is `portal/views.py: photo` (staff only, not cached). Documents added to borrow and lend requests follow the same rule: one staff-only, uncached view, which also records who opened each file. The agreement PDF goes to its signers through the API (`agreements/api/views.py`), uncached and checked against its fingerprint, and to staff through `portal/views.py: agreement_file`.
- Approve/reject live in `registration/services.py`; password login in `backend/accounts/` + `mobile/lib/features/account/`; user CRUD in `portal/services.py`. Only approved users can have a password.
- Shared look: weave, brand mark and badges are in `mobile/lib/core/widgets/` (`weave.dart`, `brand_mark.dart`) and in `backend/static/img/` + `tokens.css`. The page frame of the app is `sheet_page.dart` (Home and Profile: `features/home/`, with the woven card `field_card.dart` and movement from `motion.dart`), that of the portal `templates/base.html`. Use them; do not restyle single screens.
- The search in the portal is `portal/search.py`. Each part checks the role, so nobody finds what they may not open.
- Web icons: `{% icon "name" %}` from `core/templatetags/ui.py`; run `backend/static/fonts/build.sh` after adding one.
- Design tokens live in three places that must match: `docs/DESIGN.md` (source), `backend/static/css/tokens.css` + `look-blue.css`, `mobile/lib/core/theme/look.dart` + `tokens.dart`. In the app, colours that differ between the looks come from `context.look`, never from a constant.

## Market and references
- The product is for **Nepal**: NPR, +977 mobile numbers, NID (National Identity Card), PAN and TDS from Nepal's IRD, Bikram Sambat (BS) dates and fiscal years, Nepali + English UI.
- Take flow and UX reference from popular Indian P2P lending platforms (e.g. LenDenClub, Faircent, Lendbox), but translate Indian concepts to Nepal: Aadhaar → NID, RBI → Nepal Rastra Bank (NRB), Form 16/26AS → TDS certificate. Reference only: never copy their branding, text or assets.
- Every user-facing mobile string goes through localization (`en` and `ne`); no hard-coded text.

## Workflow
- One feature or build step per session. Show a short plan first and wait for my OK. Order: model → service → tests → template views → API → Flutter.
- Show test output before saying something works.
- Use `/build-step <number>` for the numbered steps in `docs/BUILD_STEPS.md`, and `/new-feature <name>` for any other feature.
- If a doc and the code disagree, or a rule above would break, stop and ask. When this repo's names or folders differ from the docs, follow the repo and note it in the first section of `docs/ARCHITECTURE.md`.
- Do not add tools or libraries that the docs do not name without asking.
- `docs/DEMO_SCRIPT.md` and `backend/demo/tests/test_demo_script.py` belong together: change both.
- Tests are written with the feature. `seed/demo_people.json` holds the correct result for each demo person.
- One commit per finished step, with a clear message.

### A task is finished only when
1. Tests pass, and you have run them.
2. The feature works on screen (or by API call) with a demo person.
3. The documentation is updated in the same commit.
4. You tell me in a few plain lines: what works, what is mock, what is not done.

### Documentation rule
Write for someone who does not code: short sentences, everyday words, and explain a technical word the first time.
- One page per feature: `docs/features/<nn>-<name>.md`, made from `docs/features/_TEMPLATE.md`.
- `docs/README.md` lists every feature with its status: Done, Partly done, or Planned. `docs/CHANGELOG.md` gets one line per change, newest first, with the date. Step 0 creates both.
- If you change behaviour, change the page. If you remove something, remove it from the page.
- Describe only what the code does today. Never describe planned work as finished.
- Use `/update-docs` to check all pages against the code.

## Corrections log
<!-- Add a one-line rule here whenever Claude makes the same mistake twice. -->
