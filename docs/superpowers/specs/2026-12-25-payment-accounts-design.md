# Payment accounts: design

**Why:** the app says "sent to your bank account", but never asks for one. Someone watching the demo will ask where the money goes.

## Decided by the user

- Ask for the account when money has to move, not at sign-up and not at the request: the fee, a lender's share, a repayment.
- There will be several ways to pay later (wallets and banks). Build what is needed now, in a way that allows that.

## Approaches

1. **One table of payment accounts with a kind (chosen).** Only `BANK` exists now. A wallet later is a new kind with its own mock, and each transfer already remembers the account it used.
2. Bank fields on the user. Less code, but a second way to pay means building it again, and an old transfer could not say which account it used.
3. A full choice of gateways now. Nothing real stands behind it, so it would be screens without a purpose.

## What it does

- "Pay the fee", "Send" and "Pay" (also paying back early) open "Your bank account" first when the person has none. Then they return to the payment, which names the account.
- Fields: bank (from a list), account number, and consent. The holder is always the name on the person's ID.
- The bank (mock) says if the account belongs to that name. It says yes, unless a failure is switched on in Demo tools.
- The server refuses a payment without an account: code `payment_account_needed`.
- The fee goes through the bank too. The wallet service and its mock stay, unused, for later.
- With a fee of 0, the borrower pays nothing before the payout, so the account is asked for when they sign.
- A transfer keeps the account it used. A refund goes back to the account the money came from. Everything else goes to the account in use.
- "My bank account" in the app shows and changes it. Not while a transfer of this person is under way. The old account stays on record.
- The API, the portal and the audit log never show the full number, only the last 4 digits.
- Demo: Sita and Prakash start without one. Maya and the seven helpers add theirs when they need it.

## Not included

A live bank, a bank login page, an SMS code when the account is changed. The checks R17 and L4 still run at the request, on invented data, before the person gave an account. `docs/BEFORE_GOING_LIVE.md` says so.
