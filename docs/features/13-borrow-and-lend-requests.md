# Borrow and lend requests

**Status:** Done. What happens after the approval is in [Listings and pledges](16-listings-and-pledges.md)
**Last updated:** 2026-12-29
**Used by:** Borrower, Lender
**Where:** Mobile app, the + button and "Requests" on the [home screen](26-app-home.md)

## What it does

A borrower asks for a loan, sees what it costs, and gets an answer within seconds. A lender says how much they want to lend and to whom. Both can follow their requests and cancel them. Staff are needed only for [special cases](14-requests-waiting.md).

## How to use it

**To borrow**
1. Tap +, then "Borrow". Type the amount, then choose the number of months and what it is for. Agree to the check and tap "See what it costs".
2. You see the monthly payment, the total interest, the yearly interest and the platform fee. You also read what lenders will see. Nothing has been sent yet.
3. Tap "Send request". You see "Approved", "Declined" with the reasons, or "Our team is checking your request".

**To lend**
1. Tap +, then "Lend". Type the amount, choose the lowest grade and the longest loan you accept. Agree to the check of your bank account.
2. Tap "Send request". No money moves: it is only a plan.

**To follow or cancel:** tap "Requests", then a request. If our team has a question, you answer it there. If they approved less than you asked for, you see both amounts. "Cancel request" asks once more before it cancels.

## The rules

**Borrow**
- From NPR 10,000 ("Smallest loan") up to NPR 500,000 with a salary or business, otherwise NPR 200,000 (the two "Most a borrower..." settings). A larger amount is refused and nothing is saved.
- From 3 to 36 months ("Shortest loan in months", "Longest loan in months"). The app offers 3, 6, 12, 24 and 36 months, for borrowers and lenders. It leaves out those outside the two settings.
- The app offers ten reasons: home repair, shop stock, business, education, medical treatment, farming, vehicle, household goods, family event, other. They are shown in the language of the app. The agreement shows them in English. The reason does not count in the credit decision.
- The two lists are only in the app. The server still accepts other lengths and reasons, so older versions of the app keep working.
- A borrower can see their own limit first: [Check my limit](25-borrowing-limit.md).
- One open request at a time. An Admin can change this under "Most open borrow requests one person can have". If more are allowed, they count together: the amounts towards the borrowing limit, and the payments towards the share of income.
- The [25 credit rules](12-credit-decisions.md) decide. Approved requests above NPR 300,000 go to staff ("Largest borrow request approved without staff").
- The fee is 2% ("Platform fee"). It is paid separately, never taken from the loan.
- The cost is shown at the highest rate allowed. After approval the rate depends on the grade, and is the same or lower.

**Lend: five checks**

| Check | If it fails |
| --- | --- |
| L1: the account is approved and not blocked | Declined |
| L2: all open lend requests and pledges together are at most NPR 1,000,000 ("Most one lender can lend in total") | Declined |
| L3: at most NPR 300,000 at once ("Largest lend request approved without staff") | Staff |
| L4: the bank account name matches the ID by 90% or more | Staff |
| L5: the phone is not linked to another account | Staff |

- The smallest amount is NPR 1,000 ("Smallest pledge"). A lender can have several requests.
- An open lend request ends after 30 days ("Days a lend request stays open").
- With "Borrow requests" or "Lend requests" set to "Always", every request goes to staff, unless it is declined.
- Every limit is checked on the server, so skipping the app does not help.

## What happens behind the scenes

The request and the person's consents are saved first. Then the checks run and the request moves to its next stage. One function makes every move, allows only the moves in [LOS.md](../LOS.md), and writes each one in the request's history and the audit log. The history can never be changed. Tapping "Send" twice, or a lost connection, makes only one request.

If the credit bureau, another service or Mifos does not answer, the request stays "Not finished". Nobody is declined because of that. The person can tap "Try again" or cancel.

A user with any request can be deactivated, but not deleted. "Reset demo" removes the requests of demo people only.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Requests, limits, checks, history | Real |
| Credit history, income, bank account name | Mock |
| Monthly payment and interest | Mifos: real with `MIFOS_MODE=live`, otherwise mock |
| Shared phone (L5) | Known only for demo people. For others the check passes |
| Money already lent (L2) | Real: open requests, pledges and [running loans](18-funding-and-payout.md) count together |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "Between NPR 10,000 and NPR 500,000" in red | The amount is outside the limits | Type another amount |
| "You already have an open borrow request..." | The limit of open requests is reached | Cancel it, or wait until it ends |
| "Not finished" | A check did not answer | "Try again" on the request's page |
| "This service does not answer right now." before the cost shows | Mifos is down | Try later. Staff: see [Mifos connection](08-mifos.md) |
| "Your account is not set up for this." | The Borrower or Lender role was taken away | An Admin can give it back |

## Try it with a demo person

The password of all demo people is `demo-himal-2083`.

| Person | Number | Ask for | You should see |
| --- | --- | --- | --- |
| Sita | 9790000101 | Borrow 200,000 for 12 months | NPR 17,583.18 a month, fee NPR 4,000.00, "Approved" |
| Ramesh | 9790000102 | Borrow 150,000 for 12 months | "Declined", because of the credit score. Approved at 13% after an Admin switches to "cap lifted" |
| Anita | 9790000103 | Borrow 50,000 for 12 months | "Our team is checking your request" |
| Laxmi | 9790000202 | Lend 400,000 | "Our team is checking your request" |
| Kamal | 9790000205 | Lend 1,200,000 | "Declined", over the lending limit |

## For developers

- Code: `backend/los/` (`services.py`; `move` is the only way to change a status), `mobile/lib/features/requests/`
- Dates in both calendars: `mobile/lib/core/format/dates.dart` (package `nepali_utils`). Money: `mobile/lib/core/format/money.dart`
- API: `/api/borrow-requests/` and `/api/lend-requests/`, see `/api/docs/`
- Tests: `backend/los/tests/`, `mobile/test/features/requests/`, `mobile/test/core/format_test.dart`
- Settings used: `max_open_borrow_requests`, `min_loan_amount`, both borrower caps, `min_term_months`, `max_term_months`, `max_rate_pct`, `platform_fee_pct`, `auto_approve_borrow_up_to`, `borrow_approval_mode`, `min_pledge`, `lender_cap_total`, `auto_approve_lend_up_to`, `lend_approval_mode`, `lend_request_days`

## Changes

- 2026-12-29: The [new home screen](26-app-home.md) moved this.
- 2026-12-28: The months and the reason are chosen from a list, no longer typed.
- 2026-12-24: Running loans count towards the limits (step 10).
- 2026-12-24: Approved requests are listed for lenders. The purpose cannot hold a phone or ID number (step 8).
- 2026-12-23: Staff can decide and ask questions, see [Requests waiting](14-requests-waiting.md) (step 7).
- 2026-12-23: Built in step 6.
