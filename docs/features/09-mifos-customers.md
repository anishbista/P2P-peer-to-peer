# Mifos customers

**Status:** Done
**Last updated:** 2026-12-23
**Used by:** Reviewer, Admin (they approve users); the rest happens by itself
**Where:** Staff web portal, "Mifos customer" on a user's page

## What it does

Mifos is the banking software behind the platform. It needs a customer record for a person before it can keep a loan for them. When staff approve a user, that record is created by itself. If the user's name or phone changes, or the user is deleted, Mifos follows.

## How to use it

1. Open a user who is waiting for review and click "Approve".
2. On the same page, under "Account", look at "Mifos customer". First it says "Waiting". After a few seconds, reload the page: it shows the customer's number in Mifos.

**Users approved before this feature existed (developers):** in `backend/`, run `uv run python manage.py create_mifos_customers`. It creates a customer for every approved user who has none, and can be run again at any time. For the real Mifos, put `MIFOS_MODE=live` in front.

## The rules

- Only approved users become customers. A rejected user does not.
- One user is one customer, even if "Approve" is pressed twice.
- Mifos gets only three things: the name, the phone number and our user number (for example `user-12`). ID photos and ID numbers stay with us.
- Approval never waits for Mifos. If Mifos is down, the customer is created later.
- Mifos does not accept the same phone number for two customers.
- When a user is deleted, the name in Mifos becomes "Deleted user", the phone is removed and the customer is closed. The number can then be used by someone else.
- A user who has a customer record can be deleted only in the portal, not under "All records".

## What happens behind the scenes

The approval and the request for a customer are saved together. The request goes through the [outbox](08-mifos.md), the waiting list for Mifos. The outbox holds only the user's number. The name and phone are looked up at the moment of sending, because lines in the outbox are never deleted. The number that Mifos gives back is saved with the user. The mock and the real Mifos each have their own numbers.

Mifos also keeps its own history of everything it was sent. The old name and phone stay in that history after a user is deleted. A live platform would need a rule for how long to keep it.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Creating, changing and closing customers | Real with `MIFOS_MODE=live`, mock when nothing is set. The page then shows "(mock)" beside the number |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "Waiting" for more than a minute | Mifos or the sender is not running | Open "Mifos": the page says which |
| "Refused" | Mifos said no, for example because the phone number is taken | Read the reason on the "Mifos" page, correct it, and click "Try again" there |
| "Not created" | The user was approved earlier, or in the other kind of Mifos | Run `create_mifos_customers` |
| "Client with externalId `user-12` already exists" | Our database was started afresh, but Mifos was not | Ask a developer to start Mifos afresh too |

## Try it with a demo person

Demo people arrive in step 4. Until then: sign up in the app, approve the user in the portal, and run `uv run python manage.py send_outbox` in `backend/`. Reload the user's page to see the customer number. Change the user's phone number and run it again: "Customer's name and phone" appears under "Last sent" on the "Mifos" page.

## For developers

- Code: `backend/integrations/services.py` (`queue_customer` and the functions below it), `backend/integrations/signals.py` (changes and deletes), `backend/integrations/models.py` (`MifosCustomer`), `backend/registration/services.py` (`approve`, `queue_missing_customers`)
- Tests: `backend/integrations/tests/test_customers.py`
- Settings used: none; environment: `MIFOS_MODE`

## Changes

- 2026-12-23: Built in step 3.
