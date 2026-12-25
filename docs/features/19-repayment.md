# Repayment and sharing it out

**Status:** Done. When a payment is late: see [Late loans, default and loss](20-late-loans.md)
**Last updated:** 2026-12-25
**Used by:** Borrower, Lender, Finance, Admin
**Where:** Mobile app: "My loans" and "My earnings". Staff web portal: "Escrow" in the menu

## What it does

The borrower pays the loan back month by month in the app. Each payment is divided among the lenders at once, to the last paisa. When everything is paid, the loan is closed.

## How to use it

**Borrower**
1. Open "My loans" and tap the loan. You see the next payment, its due date, all instalments, and what you have paid.
2. Tap "Pay NPR ... now", then "Pay". The money comes from your [bank account](24-payment-accounts.md).
3. To finish early, tap "See what it costs today". You see the amount first. Tap "Pay" to close the loan, or "Go back".

**Lender**
1. Open "My earnings". At the top: lent, received, interest, still to come, late and lost, for all your loans together.
2. Tap a loan to see each payment that came back, and your part of the next one.

**Finance**
1. Open "Escrow". "Borrowers' escrow" shows our balance beside the one in Mifos. It is normally NPR 0.00, because the money goes on to the lenders at once.
2. "Money that did not reach its person" also lists lenders who could not be paid. Click "Try again".

## The rules

- A payment is always one whole instalment, the oldest unpaid one first.
- An instalment can be paid from the day after the one before it was due. So a borrower can be at most one instalment ahead.
- The borrower gets a reminder 3 days before the due date ("Days before the due date to remind the borrower"), and one on the day.
- **Paying everything back early** costs the loan that is left plus the interest up to today. Mifos works out the amount. It changes every day, so the app asks for it again each time.
- After an instalment was paid before its due date, paying everything back has to wait until that date.
- Loan and interest are divided separately, by each lender's share. Paisa that cannot be divided go to the lenders who are furthest behind. Lenders with equal shares are never more than 1 paisa apart in one payment, and the same one does not miss it every time. After the last payment everyone has exactly their share back, plus interest.
- "Still to come" is what a lender gets if the borrower pays everything. It is not certain.
- "Late" is the part that should have come already. "Lost" is what was [written off](20-late-loans.md) and has not come back since.
- What is paid back no longer counts towards the limits of the borrower and the lenders. A closed loan counts as "Loans repaid here" in the [credit rules](12-credit-decisions.md).
- Pressing "Pay" twice pays once. A message from the bank that comes twice changes nothing.

## What happens behind the scenes

The borrower's bank sends the money to Borrowers' escrow, an account that only passes money on. When the bank confirms it, the payment is saved and divided, and the bank is asked to pay each lender. The borrower and the lenders get a [message](15-messages.md).

Mifos gets the same through the outbox: a deposit in escrow, the payment on the loan, and one withdrawal for each lender. Mifos closes the loan by itself after the last payment. If Mifos is down, people notice nothing and the books follow later. Only "See what it costs today" needs Mifos at that moment.

The interest is never worked out here. It comes from the payment table of Mifos, or from the amount Mifos gives for closing early.

Payments and lenders' parts cannot be changed or deleted, not even in the database. "Reset demo" removes those of demo people.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Bank | Mock. No real money moves |
| Dividing, records, reminders, limits | Real |
| Loan account, closing amount, escrow books | Mifos: real with `MIFOS_MODE=live`, otherwise mock |
| Demo borrowers who pay by themselves | Only in the demo, see [Demo tools](11-demo-tools.md) |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "The last payment did not work." | Often too little money in the bank account | Try again. No money left the account |
| "Your payment table is being prepared." | Mifos has not opened the loan yet | Look again in a moment. If it stays, check that `send_outbox` runs |
| "Your last payment is still being booked." | Mifos does not have the last payment yet, so it cannot give the right amount | Try again in a moment |
| "The amount has changed." | A new day has begun since the amount was shown | Look at the new amount |
| "Payment is late" | An instalment was not paid on its day | Pay it. It is the first one in line |
| A lender sees "On its way" for a long time | The bank could not pay the lender | Finance click "Try again" on the Escrow page |

## Try it with a demo person

Start `uv run python manage.py send_outbox --watch` first, or the payment table does not appear.

**The whole loan:** bring Sita's loan to "Paid out", as in [Funding and payout](18-funding-and-payout.md). Then click "Next month" on the Demo tools page 12 times. Sita pays by herself each month. Her loan ends as "Paid back": NPR 210,998.15 in total. Each of her eight lenders has NPR 25,000 back, plus about NPR 1,374.77 interest.

**By hand:** before a click, open "My loans" as Sita and pay the instalment yourself. The next click then does not pay it again.

**Early:** as Sita, tap "See what it costs today". One day after the payout it is NPR 200,053.76.

**Someone stops:** Maya pays three instalments and then no more. After the fifth month her lenders see an amount under "late".

## For developers

- Code: `backend/money/` (`services.py`, `split.py` divides, `overview.py` is what the app shows), `backend/loans/`, `mobile/lib/features/loans/`
- API: `GET /api/loans/`, `GET /api/loans/<id>/`, `POST .../pay/`, `GET` and `POST .../payoff/`, `GET /api/lender/portfolio/`, `GET /api/lender/portfolio/<pledge id>/`
- A `Repayment` is one try of the borrower, its `LenderPart`s are how it was divided. The transfers are `MoneyMove`s of the kinds `REPAYMENT` and `PAYBACK`
- `split.split` is pure and adds up exactly. The app's "still to come" uses it too, so it equals what comes later
- Early closing is the "foreclosure" of Mifos. Its "prepayLoan" would ask for the interest of all months. After an instalment that was paid before its due date, Mifos counts a part of the interest as loan until that date. That is why closing has to wait
- `loans.services.move` is the only way to change the status of a loan
- Tests: `backend/money/tests/test_split.py`, `backend/money/tests/test_repayment.py`, `mobile/test/features/loans/loans_test.dart`
- Settings used: `repay_reminder_days`, `escrow_max_days`

## Changes

- 2026-12-25: The payment names the bank account it comes from.
- 2026-12-24: Late loans and losses have their own page (step 12).
- 2026-12-24: Built in step 11.
