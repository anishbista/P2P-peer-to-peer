# Guide for staff

You work in the staff portal, in a web browser: http://localhost:8000/portal/ on the demo computer. This guide goes through the work of a day. Each part links to a page with all details.

This is a demo: the people and the money are not real.

## Who does what

| Role | Work |
| --- | --- |
| **Reviewer** | New users, requests, late loans, complaints |
| **Finance** | Escrow, Mifos, the daily check, late loans, complaints |
| **Admin** | Everything, also rules, limits, staff accounts and the demo tools |
| **Auditor** | Reads the audit log |

The pages are in the bar on the left. You see only those of your role. A small number shows what waits for you. An Admin gives roles under "Staff". Details: [Roles and access](../features/04-roles-and-access.md).

## Find someone

Type a name, a mobile number, or the first letters of a loan number into the search at the top. Pressing `/` takes you there. You find users, requests and loans, but only those your role may open.

![Search](img/staff-search.png)

## Every morning: the dashboard

![The dashboard](img/staff-dashboard.png)

- **Daily check:** it should say "All good".
  - "Could not compare everything": a change is still on its way, or Mifos does not answer. Open it and click "Check now" a little later.
  - "Problem found" is urgent: open it and tell a developer. Never try to correct a number yourself.
- **Month by month:** what was lent and what came back, and how much money is in late loans. Choose 3, 6 or 12 months, or everything. Click a month to see its loans.
- **Running loans:** green is on time. Click a late group to see its loans.
- **Requests on their way:** how many are at each stage. A Reviewer can click a stage to see them.

The page updates by itself every minute.

Details: [Dashboard and daily check](../features/21-dashboard-and-daily-check.md).

## Reviewer: new users

1. "Users", then "Waiting for review".
2. Click a name. Compare the ID photo, the selfie and the details.
3. "Approve", or "Reject…" with a reason. The user reads your reason.

Details: [User approval](../features/02-user-approval.md).

## Reviewer: requests

Most requests are decided by the rules. Only those that need a person come to you.

![A request that needs a person](img/staff-request.png)

1. "Requests". The oldest is on top.
2. Read "Why it needs a person", and then the rules below.
3. Decide on the right:
   - **Approve.** You can type a lower amount. Then the user reads your reason.
   - **Ask a question…** The user answers in the app and can add files.
   - **Decline…** The user reads your reason.

**Never decide by** caste, religion, ethnicity, gender, marital status or home district. The page does not show them.

Nobody can approve against a stop rule, such as the blacklist. Details: [Requests waiting](../features/14-requests-waiting.md).

## Finance: escrow

![Escrow](img/staff-escrow.png)

- "By our records" and "In Mifos" must be equal.
- Money may stay for one day at most. A red line warns you when it is longer.
- "Money that did not reach its person": click "Try again".

Details: [Funding and payout](../features/18-funding-and-payout.md).

"Mifos" shows changes that could not be sent to the core banking system. Read the reason, have it corrected, and click "Try again". Details: [Mifos](../features/08-mifos.md).

## Reviewer and Finance: late loans

![A write-off waits for a second person](img/staff-write-off.png)

- The app reminds the borrower once a week. **Never threaten anyone, and never contact family or friends.**
- After more than 90 days a loan is defaulted. Then one of you can ask to write it off, and **another** person must approve. It cannot be undone, and the lenders lose the money.
- If you lent or borrowed money in the loan yourself, others must decide.

Details: [Late loans](../features/20-late-loans.md).

## Reviewer and Finance: complaints

![A complaint](img/staff-complaint.png)

The one to answer first is on top. You have 7 days, and one answer. Write simply and kindly: the user reads exactly what you type. Details: [Complaints](../features/22-complaints.md).

## Admin

| Page | What for |
| --- | --- |
| Credit rules | The 25 credit rules. You ask for a change, and **another** Admin approves it: [Credit decisions](../features/12-credit-decisions.md) |
| Settings | All limits, and the scenario: [Platform settings](../features/05-platform-settings.md) |
| Staff | Accounts and roles |
| Audit log | Who did what: [Audit log](../features/06-audit-log.md) |
| Bank balances | How much invented money each user has: [Bank balances](../features/27-bank-balances.md) |
| Demo tools | Move the date, helpers for a presentation, two accounts with data, start again: [Demo tools](../features/11-demo-tools.md) and the [demo script](../DEMO_SCRIPT.md) |

![Demo tools](img/staff-demo-tools.png)

## Three rules for everyone

1. **Everything is written down.** The audit log keeps who did what, for good. Do not write names or phone numbers into a reason.
2. **Nobody works alone** on a write-off or a change of the credit rules.
3. **Open an ID photo or a file only when you need it.** The audit log keeps who opens a file of a request.
