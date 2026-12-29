# Demo tools: people, clock, failures and reset

**Status:** Done
**Last updated:** 2026-12-29
**Used by:** Admin
**Where:** Staff web portal, "Demo tools" in the menu

## What it does

These tools make it possible to show the platform without waiting and without real people. An Admin can move the date forward, make a service fail on purpose, use 319 invented people, and start the demo again.

## How to use it

**Add the demo people:** click "Reset demo…" and confirm, or run `uv run python manage.py load_demo` in `backend/`. The command adds only who is missing.

**Sign in to the app as a demo person:** the page lists 19 people with their numbers. Use the number without +977, and the password `demo-himal-2083`. Kiran has no password, because he was never approved. He signs in with the code `123456`.

**Show the platform to others:** follow the [demo script](../DEMO_SCRIPT.md). Two buttons make it possible with one phone:
- "Prepare Maya's loan", before the audience comes. She asks, four lenders pledge, everyone signs and pays, and her loan is paid out.
- "Let the other lenders act", during the demo. Seven lenders, from Hari to Binod, take their next step for every demo loan that waits for lenders: pledge, sign, or send their money. Click again for the step after that.

**Show everything without playing it first:** right after a reset, click "Make the two accounts". It takes up to 6 minutes with the real Mifos, and about one minute with the mock. Load the page again to see "Ready". Both people borrow and lend:

| | Account 1: Bishal, `9790001177` | Account 2: Niraj, `9790001165` |
| --- | --- | --- |
| Borrowing | A running loan with 7 of 12 instalments paid, and one that is paid back | A loan with a late payment |
| Requests | A loan to sign | One that was declined, with the reason |
| Lending | Loans that are running, late, paid back and lost, and a share to send | Loans that are running, paid back and lost, and a question from staff |
| Complaints | Answered | Open |

Staff then find a new user (Nisha), two requests that wait, a late loan, a written-off loan and money in escrow.

**Move the date:** click "Next day" or "Next month". The new date shows after a few seconds.

**Make a service fail:** choose a failure under "Fail on purpose" and click "Save failures". A red line reminds you until everything is back to "Works normally".

**Start again:** click "Reset demo…", read the page, and click "Reset demo".

## The rules

- Only an Admin sees the page. On a platform with development mode off, none of these tools work.
- All demo people have the surname "Demo". Their details and phone numbers are invented.
- 7 borrowers and 12 lenders have a story, from `seed/demo_people.json`. 200 more borrowers and 100 more lenders are a crowd. They are the same people every time.
- Mifos moves first. If it does not answer, no date moves, so both dates are always the same.
- After it was moved, the date stands still until someone moves it again or resets the demo.
- Clock times, such as those in the audit log, stay real.
- A failure applies to everyone.
- The two accounts are made only when their people have no requests and no service fails on purpose. While they are made, the other tools wait.
- For them the date moves seven months on. A reset deletes them and brings the date back.
- The helpers follow all rules, because they use the same functions as the app. They never act as Prakash or Sita: those are yours to play.

**What "Reset demo" puts back:** the demo people and everything they did (also their [requests](13-borrow-and-lend-requests.md), [pledges](16-listings-and-pledges.md), [agreements](17-agreement-and-signing.md), [payments and loans](18-funding-and-payout.md), [repayments](19-repayment.md), added files, [bank accounts](24-payment-accounts.md) and [messages](15-messages.md)), the date, the failures, the scenario, all limits and the [credit rules](12-credit-decisions.md).
**Others who met a demo person:** if another user pledged to a demo borrower, their amount comes back. If a demo lender pledged to a full loan of another user, that loan ends.
**What stays:** staff accounts, users who signed up themselves (also Nisha), and the audit log.

## What happens behind the scenes

"Next day" first sends what waits for Mifos. Then it moves the date in Mifos and here, and starts the end-of-day job in Mifos. "Next month" does the same in one jump, to the same day of the next month. From the last day of a month it goes to the last day of the next one, so no payment is missed.

When the date moves, demo borrowers pay their [instalments](19-repayment.md) by themselves, as `repayment_script` in `seed/demo_people.json` says. Sita, Ramesh, Anita and Nirmala pay on time. Maya pays three and stops, so her loan becomes [late](20-late-loans.md). At the end the [daily check](21-dashboard-and-daily-check.md) runs for the new day. The crowd and people who signed up themselves never pay by themselves.

The demo people are added as if staff had approved them. Their approvals are not in the audit log, and only the 19 have pictures. Kiran goes through the real sign-up until the ID check stops him. Approved people become [Mifos customers](09-mifos-customers.md). After a reset they are still the same customers, unless they were deleted.

The clock, each failure and each reset are written in the audit log. A reset does not remove entries from the books in Mifos: loans stay there. Money that is still in escrow is taken out with a new entry.

The two accounts are made by the small program that also sends to Mifos (`send_outbox --watch`), because a web page may not work for that long. It uses the same functions as the app and the portal. Where a second member of staff is needed, it uses the account `demo-helper`. Nobody can log in with it, and the audit log shows its name, not that of a colleague.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Demo people | Invented |
| Date and end-of-day job in Mifos | Real with `MIFOS_MODE=live`, otherwise mock |
| Failures | Only the mocks can fail on purpose. To see the real Mifos fail, stop it |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "No answer from Mifos..." or "The mock Mifos is set to not reply." | The date can only move together with Mifos | Start Mifos, or switch the failure off |
| "The date moved, but the end-of-day job did not finish" | The job in Mifos failed or was slow | Click "Next day": the next job closes the missed day too |
| "Another user has the number of DEMO-..." | Someone signed up with a demo person's number | Change that user's number, then try again |
| "The other lenders have nothing to do now." | Someone else has the next step | Take it on the phone, as Prakash or Sita |
| "Maya's loan does not go on." | A service fails on purpose, or Mifos does not answer | Set everything to "Works normally" and click again. It goes on where it stopped |
| "Waiting for the helper program" does not change | The small program does not run | Start `send_outbox --watch`. On the server: `sudo systemctl restart p2p-worker` |
| "These people have loans or requests already." | The accounts were made before, or someone used them | Reset the demo, then click again |
| "The helper program stopped halfway." | It was started again in the middle | Reset the demo, then click again |
| Demo people cannot sign in any more | A reset signs them out | Sign in again |

## Try it with a demo person

Sign in to the app as Sita (`9790000101`). On the "Demo tools" page, click "Next month": the date is a month later there and on the "Mifos" page. Change Sita's phone number on her page, then reset the demo. Her number and the date are back.

## For developers

- Code: `backend/demo/` (`people.py`, `services.py`, `helpers.py` for the two buttons, and `showcase.py` for the two accounts; the job is `DemoJob` in `backend/core/models.py`), `backend/core/clock.py`, page in `backend/portal/`
- Ask `core.clock.today()` for the date, never the computer
- A new kind of record of a user must be added to `_forget_what_they_did` in `backend/demo/services.py`, or a reset leaves it behind
- Tests: `backend/demo/tests/test_demo.py`. `test_stories.py` takes all 19 people with a story from the sign-up to their end, and `test_demo_script.py` does the demo script twice in a row, and `test_showcase.py` makes the two accounts
- Settings used: `DEMO_TOOLS` (follows `DEMO_SERVICES`)

## Changes

- 2026-12-29: A button that makes two accounts with data.
- 2026-12-24 (step 14): Two buttons for a presentation. The small program that sends to Mifos no longer stops when a reset happens at the same moment. "Next month" no longer falls behind when the demo starts at the end of a month.
- 2026-12-24 (step 10): A reset also removes payments and loans. Adding the demo people sets up the mock Mifos.
- 2026-12-24 (step 9): A reset also removes agreements and their files.
- 2026-12-24 (step 8): A reset also removes listings and pledges.
- 2026-12-23 (step 5): A reset also brings back the credit rules.
- 2026-12-23: Built in step 4.
