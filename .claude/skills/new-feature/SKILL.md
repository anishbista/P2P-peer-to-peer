---
name: new-feature
description: Build one P2P feature end to end (Django model, service, templates, API, Flutter screen, tests) following the project's standard structure. Use when the user asks to add or build a feature.
---

Build the feature named in the arguments: $ARGUMENTS

1. Read `docs/SPEC.md` for this feature. If it is missing or vague, interview the user and write the section to SPEC.md first. Stop and confirm.
2. Read the reference feature named in `CLAUDE.md` (if one exists) and copy its structure exactly.
3. Write a short plan (files to touch, models, service functions, endpoints, screens) and wait for approval.
4. Backend: model + migration → `services.py` → service tests. Run `uv run pytest` on those tests until they pass.
5. Web: template views calling the services, templates using `docs/DESIGN.md` tokens. Add view tests.
6. API: serializers + API views calling the same services. Regenerate `docs/openapi.yaml`. Add endpoint tests.
7. Mobile: models from the schema → repository → Riverpod providers → screen. Run `flutter analyze && flutter test`.
8. Report: list files changed and paste the final test output. Do not claim success without it.
