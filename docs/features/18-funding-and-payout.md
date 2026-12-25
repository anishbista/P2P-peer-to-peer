# Funding and payout

**Status:** Done. Paying back: [Repayment](19-repayment.md)
**Last updated:** 2026-12-25
**Used by:** Borrower, Lender, Finance, Admin
**Where:** Mobile app: "My requests" and "My pledges". Staff web portal: "Escrow" in the menu

## What it does

When everyone has signed, the money moves. The borrower pays the platform fee, each lender sends their share, and the borrower gets the whole loan. If anything goes wrong, everyone gets their money back.

The lenders' money goes through an **escrow account**: an account that only passes money on. The platform never keeps it.

## How to use it

**Borrower**
1. Open the message, then tap "Pay the fee of NPR ...". The first time, the app asks for your [bank account](24-payment-accounts.md). Confirm with "Pay".
2. Wait for the lenders. When the money is in your bank account, the request says "Paid out".

**Lender**
1. When the borrower has paid the fee, you get a message. Tap it, then "Send NPR 25,000 now". The first time, the app asks for your [bank account](24-payment-accounts.md). Confirm with "Send".
2. The page shows where your money is: on its way, arrived, or on its way back.
3. When the borrower is paid, your pledge says "Lent".

**Finance**
1. Open "Escrow". The top shows how much is in Lenders' escrow by our records and in Mifos. "Equal" is good.
2. "Money that did not reach its person" lists refunds that failed. Click "Try again".
3. "All transfers" shows every transfer. The buttons above it show only one status.

## The rules

- The order is fixed: fee, shares, payout. The fee comes first, so that no lender's money waits for it.
- The borrower has 2 days to pay the fee. Then the lenders have 2 days to send ("Days to pay the fee, and then to send the money"). Who has not paid gets a reminder each day.
- When the first share has arrived, the others have until the next day, because money may stay in escrow for 1 day ("Most days money may stay in escrow").
- The borrower is paid only when every share has arrived.
- The loan ends and everyone is refunded, also the fee, when:
  - a lender's transfer or the payout fails
  - someone does not pay in time
  - the borrower's account was blocked, or the interest is above the highest rate allowed today
- A fee payment that was cancelled can be tried again until the last day. A lender's failed transfer cannot: the loan ends.
- Money that arrives after the end goes back too.
- Nothing counts before the bank confirms it. If the same message comes twice, the second one is noted and changes nothing.
- Each transfer has its own key. Pressing "Send" twice sends once.
- After the payout, the money counts as lent and owed: towards the lender's NPR 25,000 for one borrower and NPR 1,000,000 in total, and towards what the borrower may borrow and pay each month.
- When money stays in escrow for more than 1 day, the Escrow page shows a red line, and the audit log gets one line a day.

## What happens behind the scenes

Every transfer is saved first and then given to the bank. If the bank does not answer, it is asked again with the same key. Each message from the bank is kept as it came.

The books in Mifos follow through the outbox: one deposit for each share, one withdrawal for the payout or for each refund. Then the loan is created, approved and paid out in Mifos. If Mifos is down, people notice nothing: the entries wait and arrive later, in the right order and only once. When the loan is open in Mifos, its final payment table is copied to our side.

A loan has the same number as its borrow request. Mifos knows only the borrower. Which lender owns how much is kept here.

Transfers, bank messages, shares and loans cannot be deleted or changed, not even in the database. A mistake is put right with a new, opposite transfer. "Reset demo" removes those of demo people, and takes money that is still in escrow out of the books in Mifos.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Bank | Mock. No real money moves |
| Rules, records, refunds, limits, warnings | Real |
| Escrow books and the loan account | Mifos: real with `MIFOS_MODE=live`, otherwise mock |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "The last payment did not work. You can try again." | The bank said no, often because there is too little money in the account | Pay again |
| "Your transfer of NPR ... failed." | Often too little money in the bank account | Nothing. No money left the account, and the loan ends |
| "This payment is not needed now." | The time is over, or it was sent already | Open the page again |
| "Your NPR ... is on its way." for a long time | The bank has not answered | "Look again" later. The platform keeps asking |
| "... on the way to Mifos" (Escrow page) | Mifos has not got every entry yet | Wait. If it stays, look at the [Mifos page](08-mifos.md) |
| "Different" (Escrow page) | Our records and Mifos do not agree, and nothing is on its way | Ask a developer to compare them |
| A red line about money in escrow | It is there for more than a day | Look at that loan. Often a refund needs "Try again" |

## Try it with a demo person

Start `uv run python manage.py send_outbox --watch` first, or the books in Mifos do not follow.

**It works:** bring Sita's loan to the last signature, as in [Agreement and signing](17-agreement-and-signing.md). As Sita, pay the fee of NPR 4,000. On the [Demo tools](11-demo-tools.md) page, "Let the other lenders act" sends the money of seven lenders. As Prakash, send NPR 25,000. Then Sita sees "Paid out", and the Escrow page shows NPR 0.00.

**It fails:** let Sarita (`9790000204`) be one of the lenders. She has only NPR 10,000 in the bank. When she sends, her transfer fails, the others are refunded and escrow is empty.

**More failures:** on the [Demo tools](11-demo-tools.md) page, under "Fail on purpose", choose one for "Bank and escrow".

## For developers

- Code: `backend/money/` (`services.py`), `backend/loans/`, the page in `backend/portal/`, `mobile/lib/features/money/`
- API: `POST /api/pledges/<id>/pay/` and `POST /api/borrow-requests/<id>/pay-fee/`. Where a payment is comes with the pledge (`payment`) and the borrow request (`fee_payment`)
- `work` hands transfers to the bank and reads its messages. `daily_work` also ends what is late, copies schedules, reminds and warns. It runs when messages are read, when the demo clock moves, and every few seconds in `send_outbox --watch`
- To stop a loan, move its request to `REFUNDED`. The money goes back by itself
- Whoever changes a transfer locks the borrow request first
- Mifos: `queue_loan`, `loan_in_mifos` and `escrow_balance_in_mifos` in `backend/integrations/services.py`
- `loans.services.owed_by` and `los.services.lent_by` count only what is not paid back yet
- Tests: `backend/money/tests/test_money.py`, `backend/portal/tests/test_escrow.py`, `mobile/test/features/money/money_test.dart`
- Settings used: `funding_days`, `escrow_max_days`, `max_rate_pct`, `platform_fee_pct`, `lender_cap_per_borrower`, `lender_cap_total`

## Changes

- 2026-12-25: The app asks for the bank account first. The fee comes from it too, no longer from a wallet.
- 2026-12-24: The Escrow page shows both accounts, and the table of failed refunds has a new name (step 11).
- 2026-12-24: Built in step 10.
