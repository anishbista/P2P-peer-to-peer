---
name: build-step
description: Build one numbered step of the P2P prototype from docs/BUILD_STEPS.md, with tests and simple documentation. Use when the user types /build-step followed by a number, or asks to do the next step.
argument-hint: "[step number]"
---

Build step $ARGUMENTS of `docs/BUILD_STEPS.md`.

1. If no number was given, read the progress table in `docs/BUILD_STEPS.md` and use the first step that is not done.
2. Read that step, then only the parts of `docs/ARCHITECTURE.md`, `docs/LOS.md` and `docs/CDE_RULES.md` it needs. Read `docs/CURRENT_STATE.md` if it exists.
3. Check that the earlier steps it depends on are done. If one is missing, say so and stop.
4. Look at the existing code first. Reuse names, folders and helpers that are already there.
5. Show a short plan in plain words: what you will build, which files change, and any question. Wait for my OK.
6. Build it in small parts. Write the tests with each part.
7. Run every check in the step's "Done when" list. Show the real result of each one. If one fails, fix it or say clearly that it failed.
8. Write or update the feature page, `docs/README.md` and `docs/CHANGELOG.md`, following the documentation rule in `CLAUDE.md`.
9. Mark the step as done in the progress table, only if every check passed.
10. Finish with a few plain lines: what works, what is mock, what is left. Then offer to commit.

Do not start the next step.
