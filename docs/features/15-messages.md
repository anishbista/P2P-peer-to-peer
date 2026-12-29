# Messages in the app

**Status:** Done. Messages about staff decisions, pledges, signing, [payments](18-funding-and-payout.md), [repayments](19-repayment.md), [late loans](20-late-loans.md) and [complaints](22-complaints.md)
**Last updated:** 2026-12-29
**Used by:** Borrower, Lender
**Where:** Mobile app, the bell on the home screen

## What it does

When something happens that a user should know, they find a message in the app, in English or Nepali: a decision, a full loan, a payment, a late loan, an answer.

## How to use it

1. The home screen shows how many messages are new.
2. Tap the bell. The newest is on top.
3. Tap a message to open its request, pledge, loan or complaint.

## The rules

- A message is sent when staff approve, approve less, ask a question or decline. Also when a repeated credit check declines a request.
- The borrower and the lenders get one when a loan has enough lenders, and when its time is over. If the borrower cancels, only the lenders get one.
- Those who have not signed an [agreement](17-agreement-and-signing.md) get a reminder each day. Everyone hears when the last person has signed, and the borrower when time ran out.
- Those who have to pay get a message, and a reminder each day. Everyone hears when the borrower is paid, or when money goes back.
- Borrowers get a reminder before an instalment is due and on the day, and hear when a payment arrived or failed. Lenders hear each time money comes back, and when the loan is closed.
- A late borrower gets a reminder on the first late day and then every 7 days. Lenders hear when a loan is late, caught up, defaulted or written off.
- Who sent a complaint hears when it is answered.
- There is no message when the answer comes at once, because the user already sees it on the screen.
- Opening the list marks everything in it as read.
- The app shows the latest 100 messages.
- A user sees only their own messages.

## What happens behind the scenes

The message is saved together with the decision: both happen, or neither. It holds a code and the amounts, never personal details. The app turns the code into a sentence in the user's language. The number of new messages is read when the home screen opens and when the user comes back to the app. "Reset demo" removes the messages of demo people.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Messages inside the app | Real |
| Phone pop-ups and SMS | Not built |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| No number on the bell | Nothing is new, or there is no connection | Open "Messages" to be sure |
| A message in English in the Nepali app | The app is older than the server | Update the app |

## Try it with a demo person

Sign in as Laxmi (9790000202) and ask to lend 400,000. In the portal, ask her a question. Go back to the app's home screen: the bell shows 1.

## For developers

- Code: `backend/notify/` (`services.tell` sends one, `TEXTS` lists them), `mobile/lib/features/messages/`
- API: `GET /api/notifications/`, `POST /api/notifications/read/`
- For a new message: add it to `TEXTS`, to `messageText` in the app, and to both `.arb` files
- Tests: `backend/notify/tests/test_messages.py`, `mobile/test/features/requests/requests_test.dart`
- Settings used: none

## Changes

- 2026-12-29: The [new home screen](26-app-home.md) has a bell for them.
- 2026-12-24: Amounts always have two decimals or none, for example NPR 2,197.90 (step 14).
- 2026-12-24: Messages about late loans and complaints (steps 12 and 13).
- 2026-12-24: Messages about instalments and closed loans (step 11).
- 2026-12-24: Messages about payments (step 10).
- 2026-12-24: Reminders to sign, and messages about signed agreements (step 9).
- 2026-12-24: Messages about full loans and loans that did not happen (step 8).
- 2026-12-23: Built in step 7.
