# Bank account of a user

**Status:** Done
**Last updated:** 2026-12-29
**Used by:** Borrower, Lender; Reviewer, Admin (see it)
**Where:** Mobile app: before the first payment, and "My bank account" under "Profile". Staff web portal: on the page of a user

## What it does

Before the first money moves, the app asks for the user's bank account. Their payments come from it, and money for them goes to it. Nobody is asked for it at the sign-up.

## How to use it

**The first payment**
1. Tap "Pay the fee", "Send NPR ... now" or "Pay NPR ... now".
2. If you have no account yet, "My bank account" opens. Choose the bank, type the account number, and tick the box.
3. Tap "Save and continue". You are back at the payment, which now says "From: Nabil Bank, ending 4321". Confirm it.

**See or change it:** tap "Profile", "My bank account", then "Use another account".

**Staff:** open "Users" and the user. "Bank account" shows the bank and the last 4 digits.

## The rules

- The account must be in the name on the user's ID. The bank is asked, and only after the user agreed.
- No account, no payment. The server checks this too, not only the app.
- One account at a time. The number has 8 to 20 digits.
- Two users cannot use the same account.
- It cannot be changed while a transfer of this user is under way.
- A refund goes back to the account the money came from, also when the user has another one now.
- When the platform fee is set to 0, the borrower pays nothing before the payout. Then the app asks for the account when they sign.
- The app, the portal and "All records" never show the whole number. The audit log only says that an account was added or replaced.

## What happens behind the scenes

The user's agreement is saved, the bank is asked, and the account is saved. A new account does not delete the old one: each transfer remembers which account it used, and that never changes.

The account has a kind. Today there is only "bank account". Wallets can be added later as another kind.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Asking for the account, rules, records | Real |
| The bank's check of the name | Mock. It says yes, unless a failure is switched on |
| Moving money | Mock. Everyone has an invented balance, whichever number they type. An Admin can [change it](27-bank-balances.md) |
| List of banks | Names of real banks in Nepal. None of them is connected, and none is a partner |

**Good to know:** the credit check looks at the bank account when someone asks to borrow or lend. At that moment they have not given one yet, so that part is invented. A real platform must ask for the account earlier.

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "The bank says that this account is not in your name." | Wrong bank or number, someone else's account, or the failure is switched on | Check both, or use your own account |
| "Enter 8 to 20 digits." | The number is too short | Type the whole number |
| "A transfer of yours is under way." | The account is in use | Wait until it has arrived |
| "The service is not available now" or similar | The bank does not answer | Try again later |

## Try it with a demo person

Sita (`9790000101`) and Prakash (`9790000201`) start without an account. Follow the [demo script](../DEMO_SCRIPT.md): the app asks Sita when she pays the fee, and Prakash when he sends his share. Any number with 8 to 20 digits works, for example `01234567890123`. Never type a real one.

**A bank that says no:** on the [Demo tools](11-demo-tools.md) page, choose "Account is in another name" for "Bank and escrow".

Maya and the seven lenders who act by themselves add an invented account when they need it. "Reset demo" removes the accounts of all demo people.

## For developers

- Code: `backend/payment_accounts/` (`services.add`, `account_of`, `needed_from`, and `banks.py` for the list), `mobile/lib/features/payment_account/`. `before_payment.dart` asks before every payment in the app
- API: `GET` and `POST /api/payment-account/`. Codes: `payment_account_needed`, `account_not_yours`, `account_in_use`
- `MoneyMove.account` is the account a transfer used. It is empty on transfers from before 2026-12-25
- **To add a wallet:** a new `Kind` with its `service` in `PaymentAccount`, that service in `SERVICES` of `money/services.py`, a list to choose from, and the wallet mock's own `owns`. The mock wallet is still in `integrations/outside/mocks.py`, but nothing uses it
- A live bank needs the account number for a transfer. The mock takes `integrations.services.bank_account`
- Tests: `backend/payment_accounts/tests/`, `mobile/test/features/payment_account/`
- Settings used: none

## Changes

- 2026-12-29: The [new home screen](26-app-home.md) moved this.
- 2026-12-25: Built. The platform fee now comes from the bank account too, no longer from a wallet.
