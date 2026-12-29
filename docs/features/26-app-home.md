# Home screen of the app

**Status:** Done
**Last updated:** 2026-12-29
**Used by:** Borrower, Lender
**Where:** Mobile app, the first screen after login

## What it does

It shows a person's own money first: what is left to pay or what was lent, the next payment, and what waits for them. A bar at the bottom leads to everything else.

## How to use it

**The bar at the bottom**

| Tap | You get |
| --- | --- |
| Home | This screen |
| Loans | "My loans". When you lend, it is called Earnings and opens "My earnings" |
| + | Borrow, Lend, or Find loans. If you can only borrow, the form opens at once |
| Requests | "My requests" |
| Profile | Your details, "My bank account", fingerprint, password, [look](28-looks.md), language, public figures, complaints and "Log out" |

**On the home screen**

- The bell opens "Messages". A number shows how many are new. The button beside it opens "Complaints".
- Someone who borrows and lends switches between "Borrowing" and "Lending" at the top.
- The eye hides all amounts on this screen, for example on a bus. Tap it again to see them.
- "Pay now" opens the loan. You still confirm there before money moves.
- Pull the screen down to read everything again.

| A borrower sees | A lender sees |
| --- | --- |
| Left to pay, and how much is paid back | Money lent, and how much came back |
| Next payment, and in how many days | Next payment expected, and in how many days |
| Number of loans, and the month of the last payment | Interest received, and what is still to come |
| Each loan, with one part of a bar for each instalment | Each loan, with a bar for what came back |
| The borrowing limit, or the offer to check it | "My pledges", and the note that money can be lost |

An open request is shown with its status. Someone new sees "Start your first loan" or "Start lending small amounts".

## The rules

- At most 3 loans are shown. "See all" opens the whole list.
- With several loans, the payment with the earliest day is the next one.
- "Pay now" only shows when the next payment can be paid today. Otherwise it says "See my loan".
- While the bank has not confirmed a payment, it says "On its way" and does not ask again.
- A late payment is orange, never red: reminders stay polite.
- The days are counted from the date of the platform, not of the phone. The [demo clock](11-demo-tools.md) can move it. Only the greeting uses the hour of the phone.

## What happens behind the scenes

The app reads the same lists as the pages behind the tabs, and adds up the amounts to the paisa. It never works out interest or an instalment. Everything is read again when a page closes, when a tab is opened, and when the app comes back to the front. If one part cannot be read, the others still work.

Whether amounts are hidden is saved on the phone only.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Everything on this screen | Real, from our server |
| The people and the money | Invented, as in the whole demo |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| A red message and "Try again" instead of the main card | The loans could not be read | Check the connection and tap "Try again" |
| The main card has no amount, only a sentence | The loan was paid out a moment ago, and its list of instalments is not there yet | Pull down a little later |
| No date above the greeting, and no "Due in ... days" | The server is older than the app | Update the server. The due date is still shown |
| Only "Home" and "Profile" in the bar | The person has no role | An Admin can give the role Borrower or Lender |

## Try it with a demo person

The password of all demo people is `demo-himal-2083`.

1. Log in as Anita (`9790000103`): she has no loan and sees "Start your first loan".
2. Follow the [demo script](../DEMO_SCRIPT.md) until Sita (`9790000101`) is paid. Her home shows what is left to pay, and 12 parts in the bar.
3. Log in as Prakash (`9790000201`): he sees the NPR 25,000.00 he lent.

## For developers

- Code: `mobile/lib/features/home/` (`home_shell.dart` tabs, `home_bar.dart`, `borrow_home.dart`, `lend_home.dart`, sums in `domain/home.dart`), `account/presentation/profile_tab.dart`, `core/widgets/motion.dart` and `field_card.dart`
- API: no new address. `GET /api/settings/` also gives `today`
- A page becomes a tab without changes: `RequestsPage` shows "Back" only when there is a page to go back to
- Tests: `mobile/test/features/home/home_test.dart`, `backend/core/tests/test_settings.py`. Other tests open pages with `openFromHome`
- Settings used: none

## Changes

- 2026-12-29: Built. It replaces the list of links.
