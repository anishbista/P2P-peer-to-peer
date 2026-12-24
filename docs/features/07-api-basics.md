# API basics

**Status:** Done
**Last updated:** 2026-12-23
**Used by:** Developers. Users notice it only when their connection is bad
**Where:** `/api/docs/` on the server

## What it does

The API is how the mobile app talks to our server. This page covers what all its parts share: signing in, one shape for errors, and a way to repeat a request safely.

## How to use it

1. Start the server and open http://localhost:8000/api/docs/. It lists every address the app can call.
2. To try one that needs sign-in, click "Authorize" and enter `Token` followed by a space and the token.

## The rules

- Every error has three parts: `code` (for programs), `detail` (plain English) and `field` (the input to correct, or empty).
- A request may carry an `Idempotency-Key`: a random text that marks one action. Sending the same request again with the same key does the work once and gives the first answer again.
- The same key with different content is refused.
- Saved answers are kept for one day. After that the key still blocks a repeat, but the answer is gone.
- Staff accounts are refused.

## What happens behind the scenes

When the app asks for a code, uploads a photo, submits or answers a question, it sends a new key. If the connection drops, it repeats the request once with the same key. So a photo or a code is never handled twice. Everything else that creates something or moves money needs a key too: a request, a pledge, a payment and a complaint. Signing needs none, because signing twice changes nothing.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Everything on this page | Real |

## When something goes wrong

| Code | Why | What to do |
| --- | --- | --- |
| `idempotency_key_required` | The key is missing or has a wrong form | Send 16 to 64 letters, digits, `-` or `_` |
| `idempotency_key_reused` | The key was used for another request | Make a new key for each action |
| `already_done` | The request was handled more than a day ago | Nothing: it was done |
| `staff_not_allowed` | A staff account used the app's API | Use the web portal |

## Try it with a demo person

Send the same `POST /api/registration/otp/request/` twice with one key. Both answers are the same, the second has the header `Idempotency-Replayed: true`, and only one code request is saved.

## For developers

- Code: `backend/core/api/` (`errors.py`, `idempotency.py`, `permissions.py`, `schema.py`), `mobile/lib/core/api/api_client.dart`
- For a new endpoint: put `@idempotent(required=True)` on `post`
- `cd backend && uv run python manage.py docs_check` fails when an app has no feature page
- Tests: `backend/core/tests/test_idempotency.py`, `backend/core/tests/test_api_basics.py`, `mobile/test/core/api_client_test.dart`

## Changes

- 2026-12-23: A repeated request with several files is compared file by file (step 7).
- 2026-12-23: Built in step 1.
