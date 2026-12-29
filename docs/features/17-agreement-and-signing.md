# Agreement and signing

**Status:** Done. What happens after the last signature is in [Funding and payout](18-funding-and-payout.md)
**Last updated:** 2026-12-29
**Used by:** Borrower, Lender. Reviewer and Admin can look
**Where:** Mobile app: open a message, "My requests" or "My pledges", then "Read and sign". Staff: on the page of a borrow request

## What it does

When lenders have promised a whole loan, the platform writes one agreement for everyone. The borrower and every lender read it in the app and sign it with a code sent to their phone. No money can move before the last person has signed.

## How to use it

**Borrower and lender**
1. Tap the message that the loan is full, then "Read and sign".
2. You see who you are in the agreement, for example "Lender 3", and your share.
3. Tap "Read the agreement". It is a PDF in English and Nepali. You can zoom in.
4. Go back and tick "I have read the agreement and I agree." The box works only after the file was opened.
5. Tap "Send me a code", type the 6 digits and tap "Sign".
6. The page shows who has signed. Later you can open the agreement again there.

**Staff:** open the borrow request. Under "Agreement" you see who signed and when, the last day, and whether the file is unchanged. "Open the agreement" shows the file.

## What the agreement says

- The amount, length, interest, fee, and a table with every payment. The payments come from Mifos.
- Each lender's share. The shares always add up to the loan, or no agreement is made.
- When the money moves, what happens if the borrower does not pay, and that the lenders carry the loss.
- "Sample, not reviewed by a lawyer" on every page.
- Dates in both calendars, AD and BS.

**Names:** everyone signs the same file, so it cannot show each person something else. It has the borrower's first name, and "Lender 1", "Lender 2" and so on. Full names, phone numbers, addresses and ID numbers are not in it. Only staff see who each lender is.

## The rules

- Everyone has 3 days to sign ("Days to sign the agreement"). From the second day, those who have not signed get a reminder each day.
- If someone has not signed in time, the loan ends. All pledges end and the amounts go back to the lend requests.
- A code works for 5 minutes, for one person and one agreement. After 5 wrong tries, ask for a new one. Asking again within a minute sends no second code: the first one still works. The app counts down until you can ask for another one. A code for logging in, or for another agreement, does not make you wait. A login code cannot sign, and a signing code cannot log in.
- A signature cannot be taken back. The borrower can still cancel the request until everyone has signed. A lender who does not want to go on does not sign.
- A loan cannot be signed when its interest is above the highest rate allowed today, or when the borrower's account is blocked.

## What happens behind the scenes

The PDF is made once, right after the last pledge. If Mifos does not answer then, the pledge still counts and the file is made later by itself.

The platform keeps a **fingerprint** of the file: a long number worked out from its content. If one letter changes, the number changes. With each signature it saves who signed, when, and the fingerprint. The file is compared with its fingerprint each time someone opens or signs it, and once more before the loan moves on. If it does not match, nobody can sign and the loan cannot be funded.

Signatures and agreements cannot be changed or deleted, not even in the database. Every signature is in the audit log, and also every time staff open a file. The app never saves the PDF on the phone. "Reset demo" removes the agreements of demo people.

## Real or mock

| Part | Real or mock |
| --- | --- |
| PDF, fingerprint, signatures, reminders in the app | Real |
| The code sent to the phone | Mock: always `123456`, nothing is sent |
| Payments in the table | Mifos: real with `MIFOS_MODE=live`, otherwise mock |
| The agreement's text | A sample. No lawyer has read it |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "The agreement is not ready yet." | Mifos did not answer when the file was made | "Try again" in a moment |
| "The code is not correct." or "This code has expired..." | Wrong or old code | Type it again, or tap "Send another code" |
| "Wait a minute before requesting another code." | Only one code a minute for the same agreement, and the last one no longer works | Wait until the button has counted down, then tap it |
| "This agreement can no longer be signed." | The time is over, or the borrower cancelled | Nothing. Your amount is free again |
| "Something is wrong with this file..." (app), "The file is missing or has changed..." (staff) | The stored file is not the one that was made | Nobody can sign it. Put the file back from a backup, or the loan ends by itself |

## Try it with a demo person

1. Fill Sita's loan as in [Listings and pledges](16-listings-and-pledges.md).
2. As Prakash (`9790000201`), open "Messages", read and sign with `123456`. You are "Lender 1" if he pledged first.
3. Do the same with Sita. "Let the other lenders act" on the [Demo tools](11-demo-tools.md) page signs for the other seven. After the last one, Sita's request says "Collecting the money". Go on with [Funding and payout](18-funding-and-payout.md).

To see reminders and the end of a loan, leave one signature out. Click "Next day" on the [Demo tools](11-demo-tools.md) page four times.

## For developers

- Code: `backend/agreements/` (`services.py`, `pdf.py`, and the text in `templates/agreements/agreement.html`), `mobile/lib/features/agreements/`
- API: `/api/agreements/<id>/`, `.../file/`, `.../code/`, `.../sign/`, see `/api/docs/`. The id is in the borrow request and in the pledge
- The lock before funding is `_check_complete`. It runs inside `los.services.move`, so nothing can go around it
- `daily_work` ends what is over and sends reminders. `money.services.daily_work` calls it: when messages are read, when the demo clock moves, and every few seconds in `send_outbox --watch`
- Signing has no Idempotency-Key: repeating it changes nothing, and the key would undo the counting of wrong codes
- The PDF is made with WeasyPrint. It needs Pango on the computer (Linux: usually there already; macOS: `brew install pango`)
- BS dates on the server: `backend/core/bs_dates.py`, with the month lengths in `seed/bs_calendar.json` (years 2081 to 2099). `mobile/test/core/bs_calendar_test.dart` checks that they equal those of the app
- The app shows the PDF with the package `pdfx`, exactly version 2.9.2. Later ones do not compile with Flutter 3.32
- Tests: `backend/agreements/tests/test_agreements.py`, `backend/core/tests/test_bs_dates.py`, `mobile/test/features/agreements/agreements_test.dart`
- Settings used: `signing_days`, `max_rate_pct`, `default_after_days_late`, `escrow_max_days`

## Changes

- 2026-12-29: The signing code has one round box for each digit.
- 2026-12-24: New agreements say that the borrower may pay everything back early, with interest up to that day (step 11).
- 2026-12-24: Built in step 9.
