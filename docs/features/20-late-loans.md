# Late loans, default and loss

**Status:** Done
**Last updated:** 2026-12-24
**Used by:** Borrower, Lender, Reviewer, Finance, Admin
**Where:** Mobile app: "My loans", "My earnings" and "Messages". Staff web portal: "Late loans" in the menu

## What it does

When an instalment is not paid on its day, the loan counts as late. The borrower gets polite reminders in the app and the lenders are told honestly. If the money does not come for a long time, two staff members can write the loan off. That means: the loan is given up, and each lender has lost their part of the money that did not come back.

## How to use it

**Borrower**
1. Open "My loans" and tap the loan. It says that a payment is late, and since when.
2. Tap "Pay NPR ... now". The oldest instalment is always first. This also works after a write-off.

**Lender**
1. Open "My earnings". "Of this, late" is what should have come by now. "Lost" is what was written off and has not come back since.
2. Tap a loan to see how it is.

**Staff: see who is late**
1. Open "Late loans". The four buttons on top are 1 to 30 days, 31 to 90 days, more than 90 days, and written off.
2. Click a name to see the instalments, the lenders and the history of the loan.

**Staff: write a loan off**
1. On the page of a defaulted loan, type a reason and click "Ask to write off". Nothing changes yet.
2. **Another** staff member opens the same page, checks the loss, and clicks "Approve the write-off". Or they give a reason and click "Turn it down".
3. The person who asked can only take it back.

## The rules

- Late days count from the due date of the oldest unpaid instalment. The day after the due date is day 1.
- From day 1 the loan is **Late**. After more than 90 days it is **Defaulted** ("Days late before default").
- When a late borrower has paid everything that was due, the loan is **Running** again. A defaulted loan stays Defaulted until it is paid back or written off.
- A borrower who paid in time is not late when only the bank is slow.
- The borrower gets a reminder on the first late day, and then every 7 days ("Days between two reminders to a late borrower"). On the day of default they get that news instead. Only in the app, and only the borrower. No threats, and never a message to family or friends. After a write-off the reminders stop.
- Lenders get a message when a loan is late, when the borrower has caught up, when it is defaulted, and when it is written off.
- There is no fee for paying late.
- The first group for staff ends at 30 days ("Days late in the first group for staff"). The second ends where default begins.
- Only a defaulted loan that is still late can be written off, and not while a payment is on its way.
- A write-off needs **two different people**. Each must be a Reviewer, Finance or an Admin, and neither may be a borrower or lender of this loan. An Admin cannot do it alone either.
- The loss is the lent money that did not come back, without interest. Each lender carries exactly the part that is missing from their share.
- A write-off cannot be undone.
- After a write-off the borrower still owes the same instalments and can pay them one by one. Each payment is divided among the lenders as before, and makes "Lost" smaller. The loan keeps the status "Written off", also when all of it is paid.
- Who has a late loan here is declined when they ask for a new one ([rule R11](12-credit-decisions.md)). A written-off loan counts as owed.
- Money that is lost no longer fills a lender's limits.

## What happens behind the scenes

A small program looks at all loans every few seconds, and when the demo clock moves. It counts the late days, changes the status, and sends what is due. Each new status is written in the audit log.

When the second person approves, the loss of each lender is saved for good. Mifos gets the write-off through the outbox, after everything that was paid before. Mifos also gives up the interest to come. Lenders never had that money, so it is not part of "Lost".

Later payments go to Mifos as "recovery payments", because Mifos takes no normal payment on a loan that is written off.

A write-off and its losses cannot be changed or deleted, not even in the database. "Reset demo" removes those of demo people.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Late days, statuses, reminders, write-off, losses | Real |
| Loan account in Mifos | Real with `MIFOS_MODE=live`, otherwise mock |
| Bank | Mock |
| Messages | Real, but only inside the app. No SMS and no phone pop-up |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "Another person must approve what you asked for." | One person tried to do both steps | Ask a colleague |
| "The amount has changed. Look at it again." | The borrower paid since the page was opened | Check the new loss, then approve |
| "The borrower is paying now." | A payment is on its way | Wait for the bank, then look again |
| "You borrowed or lent money in this loan." | Nobody decides about their own money | Others must decide |
| "The account of the first person is gone." | It was deleted, so nobody can check that there are two people | Turn it down, and ask again |
| A loan is late but still says "Running" | The small program does not run | Start `send_outbox --watch` |

## Try it with a demo person

Start `uv run python manage.py send_outbox --watch` first. You need two staff accounts, for example one Reviewer and one Finance.

1. On the [Demo tools](11-demo-tools.md) page, click "Prepare Maya's loan". Her loan of NPR 100,000 is paid out, with four lenders of NPR 25,000 each.
2. Click "Next month" on the Demo tools page. She pays three times by herself, then stops.
3. After the fifth click her loan is Late, in the group 1 to 30 days. After the sixth it is in the group 31 to 90 days. After the seventh it is Defaulted. From August to October click "Next day" once or twice more, because three months with February in them have less than 91 days.
4. Ask for the write-off with one account and approve it with the other. The loss is **NPR 75,925.71**.
5. Sign in to the app as one of her lenders. "Lost" shows about **NPR 18,981.43**.
6. Sign in as Maya and pay an instalment. The lenders get their part, and "Lost" goes down.

## For developers

- Code: `backend/recovery/` (reminders, messages, write-off, staff pages), `backend/loans/services.py` (late days and statuses), `backend/portal/templates/portal/late.html` and `late_loan.html`, `mobile/lib/features/loans/`
- `loans.services.follow_late_days` gives a loan the status that fits. `move` sends the signal `loan_moved`, and `recovery` sends the messages
- `recovery.services.daily_work` runs after `money.daily_work`. The demo clock runs it after the demo people have paid, or people who pay on time would be late for a moment
- Tables: `WriteOff` (who asked, who decided, the loss) and `LossRecord` (one for each lender)
- "Lost" in the app is the share minus all loan money that came back. `LossRecord` keeps what it was on the day of the write-off
- In Mifos: `writeoff`, and `recoverypayment` for what comes later. The real one also takes a recovery that is too high, so our own check is the only one
- Tests: `backend/recovery/tests/test_recovery.py`, `backend/portal/tests/test_late.py`, `mobile/test/features/loans/loans_test.dart`
- Settings used: `default_after_days_late`, `late_reminder_days`, `late_group_days`

## Changes

- 2026-12-24: Built in step 12.
