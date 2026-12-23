---
name: update-docs
description: Check every feature page against the code and update the documentation in simple terms. Use when the user types /update-docs, asks to document a feature, or after code has changed without a docs change.
argument-hint: "[feature name, or empty for all]"
---

Update the documentation for: $ARGUMENTS (if empty, all features).

1. Find what changed. Compare the code with the last commit that touched `docs/`. If there is no such commit, go through every app.
2. List the features that exist in the code now: mobile screens, staff pages, API paths, background jobs and settings.
3. For each one, open or create its page in `docs/features/` from `_TEMPLATE.md`.
4. Read the code before you write. Take limits and messages from the code and settings, not from memory or from older docs.
5. Write for someone who does not code:
   - Short sentences and everyday words.
   - Explain a technical word the first time, in a few words.
   - Use the exact button and screen names.
   - Give one example with a demo person and real numbers.
6. Remove anything that is no longer true. Mark planned work as Planned.
7. Update `docs/README.md` (list of features and status) and add a line to `docs/CHANGELOG.md`.
8. Update `docs/ARCHITECTURE.md` if a module, table, API path or Mifos call changed.
9. Finish with a short list: pages added, pages changed, and anything in the code you could not explain.

Do not change application code while updating docs. If you find a bug, report it.
