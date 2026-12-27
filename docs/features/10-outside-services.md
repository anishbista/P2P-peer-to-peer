# Outside services and consent

**Status:** Done
**Last updated:** 2026-12-25
**Used by:** New users (National ID check), borrowers (credit history, income, bank account), lenders (bank account), everyone who pays ([their own account](24-payment-accounts.md))
**Where:** Mobile app, step 5 of sign-up and [borrow and lend requests](13-borrow-and-lend-requests.md). Records: staff web portal, "All records"

## What it does

The platform needs answers from others: is this person who they say they are, do they repay their loans, did the money arrive? A real platform would ask the National ID register, a credit bureau and a bank. In the demo, stand-ins called **mocks** answer. Nobody is checked before they agree to it.

## How to use it

**As a new user**
1. In step 5 of the sign-up, check the details read from your National ID card.
2. Tick "I agree that these details are compared with the National ID register, to confirm who I am". The button works only after that.
3. Tap "Confirm and save". If the details match, you go on to the face scan.

**As staff:** an account made with `createsuperuser` can open "All records", then "Consents" (who agreed to what, why and when) or "Service calls" (which checks were made and how they ended).

## The rules

- Every check of a person needs its own consent, saved before the check.
- Every check is recorded with how it ended: for example "match", "mismatch" or "no reply". What the service told us is not kept there.
- One National ID number can belong to only one account.
- A user whose ID does not match stays at step 5. They can correct the details and try again, but cannot submit.
- The same person always gets the same answers.
- A bank transfer has its own key, so asking twice pays once.
- A transfer fails when there is too little money in the account. Who pays what is in [Funding and payout](18-funding-and-payout.md).

## What happens behind the scenes

Each service has one fixed list of questions that our code may ask. Today only a mock answers them. A real service can take its place later without changing the rest. For a payment, the mock first accepts the order. Whether it worked comes afterwards as a message, as with a real bank.

## Real or mock

| Part | Real or mock |
| --- | --- |
| National ID, credit bureau, income check, bank and escrow, SMS codes | Mock. They work only on a development computer |
| Wallet | Mock, kept for later. Nothing uses it today |
| Consent and check records | Real |

What the mocks answer: for a [demo person](11-demo-tools.md), what `seed/demo_people.json` says. For anyone else, answers worked out from their phone number, and their ID always matches.

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "The name or birth date does not match the National ID register..." | The details differ from the register | Correct them to be the same as on the card |
| "This National ID number is not in the register..." | Wrong number | Check the number on the card |
| "Another account already uses this National ID..." | The person signed up before with another phone number | Sign in with that number |
| "This service does not answer right now. Try again later." | The service gave no reply | Try again later. In the demo: see "Fail on purpose" on the Demo tools page |

## Try it with a demo person

Kiran Demo has another name in the register. In the app, enter his number `9790000105` and the code `123456`. You land on step 5. Tick the box and confirm: the app says that the details do not match. His only records are National ID checks, never a credit check.

## For developers

- Code: `backend/integrations/outside/` (`interface.py`, `mocks.py`), `backend/integrations/services.py` (`give_consent`, `check_...`, `request_payment`, `payment_messages`), `backend/registration/services.py` (`confirm_nid`), `mobile/lib/features/registration/presentation/steps/nid_confirm_step.dart`
- Do not call a `check_...` function inside a transaction that may be undone: its record would vanish too
- Tests: `backend/integrations/tests/test_outside.py`, `backend/registration/tests/test_services.py`
- Settings used: `OUTSIDE_MODE` (follows `DEMO_SERVICES`)

## Changes

- 2026-12-25: The bank also says if an account is in the user's name. The wallet is not in use any more.
- 2026-12-24: Bank transfers and the wallet are in use (step 10).
- 2026-12-23: Built in step 4.
