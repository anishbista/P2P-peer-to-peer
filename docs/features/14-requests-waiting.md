# Requests waiting for staff

**Status:** Done
**Last updated:** 2026-12-29
**Used by:** Reviewer, Admin. Borrowers and lenders answer questions in the app
**Where:** Staff web portal, "Requests" in the menu. In the app: "Messages", or "My requests"

## What it does

Most [borrow and lend requests](13-borrow-and-lend-requests.md) are decided within seconds, without staff. Only the special cases come to this page. A Reviewer sees why a request needs a person, looks at the checks, and approves, asks a question or declines.

## How to use it

**Staff**
1. Open "Requests". The oldest request is on top, with the reason it needs a person.
2. Click a person. You see the amount, all 25 rule results for a borrower or the five checks for a lender, and the history.
   After the approval, the same page lists the [pledges](16-listings-and-pledges.md), and later who has signed the [agreement](17-agreement-and-signing.md).
3. Under "Your decision", choose one:
   - **Approve:** type a reason and click "Approve".
   - **Approve less:** type a lower amount first. The user sees both amounts and your reason.
   - **Ask a question:** the request moves to the tab "Waiting for the user" and comes back when they answer.
   - **Decline:** the user sees your reason.

**The user**
1. The bell on the home screen shows 1. Tap it, then the message.
2. Type an answer. Tap "Camera", "Gallery" or "PDF" to add a file. Tap "Send answer".

## The rules

- **Who comes here** is in the tables of [LOS.md](../LOS.md). An Admin can send every request here with the settings "Borrow requests" and "Lend requests" ("Always" or "When needed"). Requests that are declined by a rule never come here.
- A reason is always required, up to 400 characters. For a normal approval only staff see it.
- Nobody can approve:
  - after a failed stop rule, or a failed check L1 or L2
  - a borrower with grade D
  - more than the person asked for, or less than the smallest loan (NPR 10,000) or pledge (NPR 1,000)
  - more than NPR 50,000 in total for a borrower without credit history ("Most a borrower without credit history can owe")
  - a lender above NPR 1,000,000 in total ("Most one lender can lend in total")
  - someone who was deactivated or lost their role
  - their own request
- A credit check is valid for 30 days ("Days a decision stays valid"). After that, or when the scenario was switched, staff must click "Run the credit check again" first. A "no" from the new check declines the request.
- While the user has an open question, staff cannot decide. The user can still cancel.
- An answer has up to 1,000 characters and 3 files: PDF, JPEG or PNG, 5 MB each. The server looks inside each file, not only at its name.
- The page does not show gender, marital status or home district, because they may never count. "ID and details" opens the user's full page.

## What happens behind the scenes

The server checks every rule again when a button is pressed. If two staff decide at the same moment, only the first counts. For a smaller amount, Mifos works out the monthly payment again and the fee is new too. No money moves.

Each decision is saved in the request's history and the audit log, together with the reason. The user gets a [message in the app](15-messages.md). The user's answer is kept only with the request, not in the audit log. Files get a random name, are never sent to the app or anyone else, and the audit log records every time someone opens one.

## Real or mock

| Part | Real or mock |
| --- | --- |
| The pages, decisions, questions, files | Real |
| Credit history, income, bank name behind the checks | Mock |
| Monthly payment | Mifos: real with `MIFOS_MODE=live`, otherwise mock |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "You can approve at most NPR ..." | The amount is over the limit for this person | Type a lower amount |
| "The credit check is out of date." | It is older than 30 days, or the scenario was switched | Click "Run the credit check again" |
| "A stop rule failed." | This can never be approved | Decline it |
| "This request is no longer waiting for staff." | Someone else decided, or the user cancelled | Nothing |
| An error about Mifos or a service that does not answer | It is down. Nothing was changed | Try again later |
| "Use a PDF, or a JPEG or PNG photo." (app) | Another kind of file, or a broken one | Choose another file |

## Try it with a demo person

| Person | Asks for | Why staff see it | Try |
| --- | --- | --- | --- |
| Nirmala | Borrow 400,000 | The amount is large | Approve |
| Anita | Borrow 60,000 | No credit history | 60,000 is refused, 50,000 works |
| Laxmi | Lend 400,000 | Where does the money come from? | Ask a question, answer it in the app |
| Nabin | Lend 100,000 | The phone is linked to another account | Decline |

Sita and Prakash never appear. Bikash and Kamal are declined at once.

## For developers

- Code: `backend/los/services.py` (from "Questions from staff" on), `backend/portal/views.py` (`requests_waiting` to `request_file`), `mobile/lib/features/requests/presentation/answer_form.dart`
- API: `POST /api/borrow-requests/<id>/answer/` and the same for lending, as a form with `text` and `files`
- `amount` is what counts from now on. `asked_amount` is what the person first asked for
- PDFs are chosen with the Flutter package `file_selector`
- Known limit: "own request" compares accounts. Staff and app users have separate accounts, so it cannot notice a staff member who also has an app account
- Tests: `backend/los/tests/test_staff.py`, `backend/portal/tests/test_requests.py`, `mobile/test/features/requests/requests_test.dart`
- Settings used: `borrow_approval_mode`, `lend_approval_mode`, `starter_limit_no_history`, `decision_valid_days`, `min_loan_amount`, `min_pledge`, `lender_cap_total`, `lend_request_days`

## Changes

- 2026-12-29: The [new home screen](26-app-home.md) has a bell for messages.
- 2026-12-24: The page also shows the agreement and its signatures (step 9).
- 2026-12-24: The page of a request shows its pledges (step 8).
- 2026-12-23: Built in step 7.
