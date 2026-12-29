# Check my limit: score and borrowing limit

**Status:** Done
**Last updated:** 2026-12-29
**Used by:** Borrower
**Where:** Mobile app, the dark card at the bottom of the [home screen](26-app-home.md)

## What it does

A borrower sees their own credit score and how much they can borrow, before they ask for a loan. If they cannot borrow now, they see why, and what can help. It is an estimate, not a promise.

## How to use it

1. On the home screen, tap "Check my limit".
2. Tick the box: you agree that your credit history, income and bank account are checked. Tap "Check my limit".
3. The card shows the most you may be able to borrow. "See details" opens the whole result. "Ask for a loan" opens the borrow form. "Check again" makes a new check.

| You see | It means |
| --- | --- |
| An amount "from … to …" | You can ask for a loan in this range |
| "Our team looks at your request before you get an answer." | A person decides, for example because there is no credit history yet |
| "You cannot borrow right now." | A request would be declined today. The reasons are below it |

The card also shows the grade, the monthly payment the income can carry, and which parts of the score are strong or weak.

## The rules

- Nothing is checked before the person agrees.
- The limit is the same number as "You can borrow up to …" after an approved request: the smaller of the [borrowing limit](05-platform-settings.md) minus what is owed here, and the loan whose instalments take 40% of the income ("Ask staff when instalments take more of the income than").
- It is worked out for a loan of 12 months. With another length the answer can differ.
- Without a credit history it is at most NPR 50,000, minus what is owed here (the starter limit).
- The lowest amount is NPR 10,000 ("Smallest loan").
- The grade is the one for the smallest loan. A larger loan can lower it.
- A check is valid for 30 days ("Days a decision stays valid"). After that, or when an Admin changes the scenario or the smallest loan, the person checks again.
- Requests above NPR 300,000 still go to our team, also inside the limit.
- Only the borrower sees the score. Lenders see the grade, as before. Points and the result of each rule stay with staff.

## What happens behind the scenes

The consents are saved, then the [25 credit rules](12-credit-decisions.md) run for the smallest loan. The decision is saved like any other and can never be changed. It is not a loan request: lenders and staff get nothing to do.

Each time the limit is shown, open requests, running loans and late payments here are counted again. The credit bureau is not asked for that.

If a service does not answer, there is no result, and nobody gets a "no" because of it.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Rules, limit, loans here | Real |
| Credit score and history, income, bank details | Mock |
| Instalment | Mifos: real with `MIFOS_MODE=live`, otherwise mock |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "This service does not answer right now." | A service or Mifos is down | Try later. In the demo: look at "Fail on purpose" on the Demo tools page |
| "Check my limit" again, although it was done | The check is out of date, or the scenario changed | Check again |
| No card at all | The person is only a lender | An Admin can give the role Borrower |

## Try it with a demo person

The password of all demo people is `demo-himal-2083`.

| Person | Number | You should see |
| --- | --- | --- |
| Sita | 9790000101 | NPR 10,000 to NPR 295,000, score 790 of 960, grade A |
| Ramesh | 9790000102 | "You cannot borrow right now.", score 610, needed 721 |
| Anita | 9790000103 | NPR 10,000 to NPR 50,000, no credit history, our team looks at it |

## For developers

- Code: `check_my_limit` and `my_limit` in `backend/los/services.py`, `look_again` in `backend/cde/services.py`, `possible_limit` in `backend/cde/engine.py`; `limit_card.dart` and `limit_screen.dart` in `mobile/lib/features/requests/presentation/`
- API: `GET` and `POST /api/borrow-requests/my-limit/`
- The `POST` takes no Idempotency-Key: its transaction would undo the record of the checks when a service is down
- Tests: `backend/los/tests/test_my_limit.py`, `mobile/test/features/requests/limit_test.dart`
- Settings used: `min_loan_amount`, both borrower caps, `review_burden_pct`, `starter_limit_no_history`, `decision_valid_days`, `borrow_approval_mode`

## Changes

- 2026-12-29: The [home screen](26-app-home.md) shows the highest amount. "See details" opens the rest.
- 2026-12-27: Built.
