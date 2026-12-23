# P2P (peer-to-peer) prototype

## Commands
Backend uses uv (Python deps in `backend/pyproject.toml`); always prefix with `uv run`.
- Backend tests: `cd backend && uv run pytest path/to/test.py` (single files while iterating, full suite before commit)
- Backend lint: `cd backend && uv run ruff check .`
- Migrations: `cd backend && uv run python manage.py makemigrations && uv run python manage.py migrate`
- Regenerate API schema: `cd backend && uv run python manage.py spectacular --file ../docs/openapi.yaml`
- Run web: `cd backend && uv run python manage.py runserver` → http://localhost:8000, API docs at /api/docs/, admin portal at /portal/, Django admin at /admin/ (staff account: `uv run python manage.py createsuperuser`)
- Mobile checks: `cd mobile && flutter analyze && flutter test`
- Phone (default for all device testing): `~/Android/Sdk/platform-tools/adb devices` to get its id, then `adb reverse tcp:8000 tcp:8000` so the phone reaches this computer's `runserver`, then `cd mobile && flutter run -d <id> --dart-define=API_BASE_URL=http://localhost:8000`
- Device test (needs `runserver`; adds a test user to the dev database, and removes the app from the phone when it ends, so install it again afterwards): `cd mobile && flutter drive -d <id> --dart-define=API_BASE_URL=http://localhost:8000 --driver=test_driver/integration_test.dart --target=integration_test/registration_test.dart`
- Emulator (fallback only): `~/Android/Sdk/emulator/emulator -avd p2p_test`, unlock with PIN `1111`. It reaches the server at the default API address, http://10.0.2.2:8000.

## Standing rules from the user (always apply, no need to be told again)
1. **One look.** Mobile and web share the same UI: same tokens, shapes, fonts, icons and page layout from `docs/DESIGN.md`. Any visual change on one side is made on the other in the same task.
2. **Mobile is for users, web is for admins.** Every user-facing feature goes in the Flutter app. Admin work (review, approve, reject, manage records) goes in the web portal. Do not build user pages on the web or admin screens in the app.
3. **Every model is registered in Django admin** (`<app>/admin.py`) in the same change that adds the model, with status fields read-only. `backend/portal/tests/test_django_admin.py` must cover it.
4. **Test mobile on the connected phone, not the emulator** (it saves memory; the phone is always plugged in by USB). Only use the emulator if no phone is listed by `adb devices`, and say so.

## Decisions (do not deviate without asking)
- Business logic lives in `services.py` of each Django app. Template views and API views both call services; never put logic in views, serializers, templates or widgets.
- Money: `DecimalField` in Django, string in JSON, `Decimal`-safe parsing in Flutter. Never float.
- Status changes (e.g. transaction/offer states) happen only through service functions, never by assigning `.status` directly.
- API changes: update the serializer/view, regenerate `docs/openapi.yaml`, then update the Flutter models and repository.
- Read `docs/SPEC.md` before building a feature and `docs/DESIGN.md` before any UI work (web or mobile).
- Reference feature: `registration` (mobile only: `backend/registration/` + `mobile/lib/features/registration/`). Copy its structure. For web pages copy `backend/portal/` (views, forms, templates).
- Domain errors carry a stable `code` (`registration/exceptions.py`); mobile translates codes in `error_text.dart`. A new code needs a string in both `mobile/lib/l10n/app_en.arb` and `app_ne.arb`, then `flutter gen-l10n`.
- Outside services (SMS, OCR, liveness) are mocked in `registration/providers.py`, only while `REGISTRATION_USE_MOCKS` is on (follows `DEBUG`). Dev OTP: `123456`.
- Mobile signs in with a DRF token (`Authorization: Token ...`). KYC images are private: never serve `MEDIA_ROOT` or return image URLs in the API. The one exception is `portal/views.py: photo` (staff only, not cached).
- Approve/reject live in `registration/services.py`; password login in `backend/accounts/` + `mobile/lib/features/account/`; user CRUD in `portal/services.py`. Only approved users can have a password.
- Shared look: weave, brand mark, badges and the sheet page are in `mobile/lib/core/widgets/` (`weave.dart`, `brand_mark.dart`, `sheet_page.dart`) and in `backend/static/img/` + `tokens.css`. Use them; do not restyle single screens.
- Web icons: `{% icon "name" %}` from `core/templatetags/ui.py`; run `backend/static/fonts/build.sh` after adding one.
- Design tokens live in three places that must match: `docs/DESIGN.md` (source), `backend/static/css/tokens.css`, `mobile/lib/core/theme/tokens.dart`.

## Market and references
- The product is for **Nepal**: NPR, +977 mobile numbers, NID (National Identity Card), PAN and TDS from Nepal's IRD, Bikram Sambat (BS) dates and fiscal years, Nepali + English UI.
- Take flow and UX reference from popular Indian P2P lending platforms (e.g. LenDenClub, Faircent, Lendbox), but translate Indian concepts to Nepal: Aadhaar → NID, RBI → Nepal Rastra Bank (NRB), Form 16/26AS → TDS certificate. Reference only: never copy their branding, text or assets.
- Every user-facing mobile string goes through localization (`en` and `ne`); no hard-coded text.

## Workflow
- One feature per session. Order: model → service → tests → template views → API → Flutter.
- Show test output before saying something works.
- Use `/new-feature <name>` to build a feature with the standard steps.

## Corrections log
<!-- Add a one-line rule here whenever Claude makes the same mistake twice. -->
