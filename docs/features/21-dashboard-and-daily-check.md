# Dashboard, daily check, public figures and downloads

**Status:** Done
**Last updated:** 2026-12-29
**Used by:** Reviewer, Finance, Admin. Auditor only for the download of the audit log. Everyone for the public figures
**Where:** Staff web portal: "Dashboard" in the menu. Mobile app: "How our loans are doing"

## What it does

The dashboard shows how all loans are doing, on one page, with charts you can click. The daily check compares our books with the books in Mifos and says loudly when they differ. Everyone can see the late loans and losses of the whole platform in the app. Staff can download lists for a spreadsheet.

## How to use it

**Dashboard (Reviewer, Finance)**
1. Log in. The dashboard is the first page.
2. Above the charts, choose how far back they go: 3, 6 or 12 months, or everything.
3. Point at a month, tap it, or move to it with the Tab key to read its numbers. Click it to see the loans paid out in it. Click again to close the list.
4. Click a group of late loans, in the bar or in the table, to open that group.
5. A Reviewer can click a stage under "Requests on their way" to see its requests. Finance sees only how many there are.
6. "Show the months as a table" gives the same numbers in words, and the interest too.

The page updates by itself every minute while it is open. The time of the last count is at the top right. "Back" in the browser goes back one click.

**Daily check (Finance)**
1. On the dashboard, click "Open the daily check". The last result is on top, with everything that was found.
2. Click "Check now" to compare everything again.

**Public figures (everyone)**
1. In the app, tap "How our loans are doing". It is on the first page before you sign in, under "Profile", and under "Find loans".

**Downloads**
1. All loans: on the dashboard (Finance). Transfers: on the Escrow page (Finance). The audit log: on its own page (Auditor).
2. Click "Download". The file opens in Excel or LibreOffice.

## What the numbers mean

| Number | How it is counted |
| --- | --- |
| Running loans | Paid out, and not paid back or written off. Late loans count too |
| Money lent | The amounts of all loans ever paid out |
| Still out | The lent money of running loans that did not come back yet, without interest |
| On time | The part of running loans with nothing late today. Written-off loans are not in it: they are under "Lost" |
| Time to find all lenders | The average number of days from the listing to the last pledge |
| Lost | Written off, and not paid back since |
| Money each month: lent | The loans paid out in that month |
| Money each month: came back | The lent money in repayments that arrived in that month, without interest |
| Money in late loans | Of the money still out, the part in loans with something late. For past months: as it was saved at the end of the month. The last point is now |
| Requests on their way | Borrow and lend requests between the first check and the payout. Requests that ended are not counted |

## The rules of the daily check

It runs once a day by itself, as soon as there is a loan. It never corrects anything.

- **Loans:** what the lenders still own together must equal the loan balance in Mifos, and so must the interest that was paid. After a write-off, the losses and what came back since must be equal too.
- **Each lender:** the shares must add up to the loan, each payment must be divided completely, and every lender must have exactly their part.
- **Escrow:** both accounts must equal Mifos. They must be empty, except for money that arrived within the last day ("Most days money may stay in escrow").
- **Changes for Mifos:** none may be refused, or wait longer than 60 minutes ("Minutes before a change that waits for Mifos counts as stuck").

There are three results:

| Result | Meaning |
| --- | --- |
| All good | Everything was compared, and everything is equal |
| Could not compare everything | Mifos did not answer, or a change is still on its way. The check tries again after an hour |
| Problem found | At least one thing is wrong. The list says what and where |

## Other rules

- The public figures never show a person or a single loan. They need no sign-in.
- At the end of each month the public figures are saved. Later changes do not touch them.
- In downloads people are numbers, such as "User 12", without names or phone numbers. The audit log keeps who downloaded what.
- Who may open a list may download it: loans and transfers for Finance, the audit log for the Auditor. An Admin may take all three.

## What happens behind the scenes

The dashboard and the public figures are counted from the records each time someone opens them, so they are never old. The results of the daily check and the figures of each month are saved and cannot be changed, not even in the database. "Reset demo" removes them, because their loans are gone.

If a payment comes in while the check is looking, it looks at that loan a second time before it reports a problem.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Counting, comparing, downloads | Real |
| The books it compares with | Mifos: real with `MIFOS_MODE=live`, otherwise mock |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "Could not update, trying again in a minute" | The server or the internet connection did not answer. The numbers are from the time shown | Wait, or open the page again |
| "Problem found" on a loan | A number here or in Mifos is wrong | Do not change records. Give the text of the finding to a developer |
| "Mifos refused it" | A change could not be saved in Mifos | Open "Mifos", read the reason and click "Try again" |
| "is in escrow since ..." | A lender or borrower could not be paid | Open "Escrow" and click "Try again" |
| "Could not compare everything" | Mifos is off, or a change is on its way | Click "Check now" a little later |
| No check for today | The small program does not run | Start `send_outbox --watch`, or click "Check now" |

## Try it with a demo person

1. On the [Demo tools](11-demo-tools.md) page, click "Prepare Maya's loan", and then "Next month". The daily check says "All good".
2. Click on until her loan is late. The dashboard shows it in its group, "On time" goes down, and the line under "Money in late loans" goes up.
3. In the app, open "How our loans are doing". The same loan is in the late money, and each month has its own line.

A wrong number cannot be entered by hand: the database refuses it. The tests switch that protection off in a test database, change one number, and the check finds it.

## For developers

- Code: `backend/reports/` (`figures.py` counts, `checks.py` compares, `exports.py` makes the files), pages in `backend/portal/`, `mobile/lib/features/figures/`
- Charts: `figures.by_month` and `los.services.under_way` count, `backend/portal/charts.py` works out where each mark goes, and the templates `includes/chart_months.html` and `chart_now.html` draw them with plain HTML and SVG. No chart library
- What was clicked is in the address (`?months=6&month=2027-03&stage=LISTED`). `static/js/dashboard.js` loads the same page and puts in only the part with `id="live"`. Without JavaScript each click opens the page again
- API: `GET /api/platform-figures/`, public
- `reports.services.daily_work` runs last in `send_outbox --watch` and when the demo clock moves. The demo clock saves the figures of a month before it leaves that month
- Tables: `DailyCheck`, `MonthlyFigure`
- `money.split` leaves a lender less than 1 paisa from their exact part of the lent money. The check uses that limit, and 1 rupee for interest
- A cell that starts like a formula gets a `'` in front, so a spreadsheet never runs it
- Tests: `backend/reports/tests/`, `backend/portal/tests/test_reports.py`, `backend/portal/tests/test_dashboard.py`, `mobile/test/features/figures/figures_test.dart`. `test_figures.py` compares the dashboard and each month with plain SQL
- Settings used: `outbox_stuck_minutes`, `escrow_max_days`, `late_group_days`, `default_after_days_late`

## Changes

- 2026-12-29: The dashboard has charts you can click, and updates by itself.
- 2026-12-29: The public figures are under "Profile" in the app.
- 2026-12-24: Built in step 13.
