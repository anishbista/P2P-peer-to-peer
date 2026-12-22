# P2P (peer-to-peer) prototype

Monorepo: Django web (server-rendered templates + REST API) and a Flutter mobile app.

## Layout
- `backend/`  Django project: templates for web, DRF API for mobile
- `mobile/`   Flutter app; talks only to the Django API
- `docs/`     SPEC.md (behaviour), DESIGN.md (UI tokens), openapi.yaml (generated API contract)

## Commands
Backend uses uv (Python deps in `backend/pyproject.toml`); always prefix with `uv run`.
- Backend tests: `cd backend && uv run pytest path/to/test.py` (single files while iterating, full suite before commit)
- Backend lint: `cd backend && uv run ruff check .`
- Migrations: `cd backend && uv run python manage.py makemigrations && uv run python manage.py migrate`
- Regenerate API schema: `cd backend && uv run python manage.py spectacular --file ../docs/openapi.yaml`
- Run web: `cd backend && uv run python manage.py runserver` → http://localhost:8000, API docs at /api/docs/
- Mobile checks: `cd mobile && flutter analyze && flutter test`
- Run mobile: `cd mobile && flutter run` (default API is http://10.0.2.2:8000 for the Android emulator; override with `--dart-define=API_BASE_URL=...`)

## Stack
Django 6.1, DRF, drf-spectacular, pytest-django · Flutter 3.32, flutter_riverpod 3 (no codegen), http

## Decisions (do not deviate without asking)
- Business logic lives in `services.py` of each Django app. Template views and API views both call services; never put logic in views, serializers, templates or widgets.
- Money: `DecimalField` in Django, string in JSON, `Decimal`-safe parsing in Flutter. Never float.
- Status changes (e.g. transaction/offer states) happen only through service functions, never by assigning `.status` directly.
- API changes: update the serializer/view, regenerate `docs/openapi.yaml`, then update the Flutter models and repository.
- Read `docs/SPEC.md` before building a feature and `docs/DESIGN.md` before any UI work (web or mobile).
- Skeleton example: `health` (backend `core/services.py` → `core/views.py` + `core/api/` → `mobile/lib/features/health/`) shows the wiring. It has no model; once a real feature is built end to end, name it here as the reference feature and copy its structure.
- Design tokens live in three places that must match: `docs/DESIGN.md` (source), `backend/static/css/tokens.css`, `mobile/lib/core/theme/tokens.dart`.

## Workflow
- One feature per session. Order: model → service → tests → template views → API → Flutter.
- Show test output before saying something works.
- Use `/new-feature <name>` to build a feature with the standard steps.

## Corrections log
<!-- Add a one-line rule here whenever Claude makes the same mistake twice. -->
