# Changelog

Newest change first.

## 2026-12-29

- **Corrected:** signing right after logging in could say "Wait a minute before requesting another code." Now each kind of code has its own minute, and the signing page counts down. See [Agreement and signing](features/17-agreement-and-signing.md).
- **Dashboard with charts:** staff see the money lent and paid back in each month, how much is in late loans, and where requests are. They can choose the time, click a month, a late group or a stage to see what is in it, and the page updates by itself. See [Dashboard](features/21-dashboard-and-daily-check.md).
- **Two accounts with data:** a button on the Demo tools page makes two people who borrow and lend, with loans that are running, late, paid back and lost. So everything can be shown without playing it first. See [Demo tools](features/11-demo-tools.md).
- **New sign-in:** the pages for the mobile number, the code and the login are light and calm, with the button at the bottom. The code has one round box for each digit, also when signing.
- **New face scan:** a dark page with a moving line, a small face that shows what to do, and a list. The check itself is still a mock. See [Onboarding](features/01-onboarding.md).
- **Corrected:** after coming back from a request or a loan, the lists under "Loans" and "Requests" could show an old status. Now they are read again.
- **New pictures** in the guides for [borrowers](guides/borrower.md), [lenders](guides/lender.md) and [staff](guides/staff.md), and in both PDFs.
- **Two looks:** everyone can choose between Danphe (green and copper) and Blue (banknbox), in the app and in the portal. See [Two looks](features/28-looks.md).
- **Bank balances:** an Admin sees and sets what each user has at the mock bank, one by one or for everyone. A payment that is larger fails. See [Bank balances](features/27-bank-balances.md).
- **New home screen in the app:** it shows your own money first (left to pay or lent, the next payment, each loan), and a bar at the bottom leads to the rest. Amounts count up, bars fill, and an eye hides the amounts. See [Home screen of the app](features/26-app-home.md).
- **Rounder shapes:** buttons and fields in the app are pills and cards are rounder. The portal has pill buttons too. The colours did not change.
- **The app knows the platform's date:** `/api/settings/` also gives `today`, so "Due in 11 days" follows the demo clock.
- **The demo server takes its code from GitHub:** before, the files were sent from a computer. Now an update is a `git pull` on the server. See [The demo on a server](HOSTING.md).
- **Only a real phone for testing:** the emulator (a pretend phone on the computer) was removed to save space, so its instructions are gone from [Current state](CURRENT_STATE.md). The app itself did not change.

## 2026-12-28

- **Lists instead of typing:** in the app, borrowers choose the reason and the number of months (3, 6, 12, 24 or 36) from a list, and lenders choose the longest loan the same way. See [Borrow and lend requests](features/13-borrow-and-lend-requests.md).
- **Corrected:** each health check of Mifos left a dead process behind. After about a day, Mifos on the server could no longer start new work. Now they are cleaned up.
- **Corrected:** someone who asked for a signing code, left the page and came back within a minute saw "Wait a minute" and no place to type the code. Now the place appears, and the code they already have works. See [Agreement and signing](features/17-agreement-and-signing.md).

## 2026-12-27

- **The demo runs on a server:** the portal, the API and the real Mifos run on a computer on the internet, with HTTPS. See [The demo on a server](HOSTING.md).
- **New settings:** `DEMO_SERVICES` turns the mocks and Demo tools on without development mode. `DJANGO_BEHIND_HTTPS`, `DJANGO_STATIC_ROOT` and `MIFOS_VERIFY_TLS` are for a server. On your own computer nothing changes. `gunicorn` was added, only for the server.
- **Check my limit:** borrowers can see their credit score and how much they can borrow before they ask for a loan, or why they cannot. They agree to the check first. See [Check my limit](features/25-borrowing-limit.md).
- **New PDF:** the [submission guide](guides/submission.pdf) goes to whoever receives the app and the portal: how to install, demo accounts, a tour, what is mock. It is made from `guides/submission.html`. The [main README](../README.md) says how to hand it over.

## 2026-12-25

- **Bank account:** the app asks for the user's bank account before their first payment: the fee, a lender's share or an instalment. It can be seen and changed under "My bank account", and staff see the bank and the last 4 digits. The platform fee now comes from the bank account too, no longer from the wallet (mock). See [Bank account of a user](features/24-payment-accounts.md).
- **Corrected:** "Prepare Maya's loan" no longer hangs when payments fail on purpose.
- **Settings file:** Django now reads the `.env` file in the main folder by itself, so `MIFOS_MODE=live` no longer has to be typed before each command. It uses the small library `python-dotenv`. The tests always use the mock of Mifos.

## 2026-12-24

- **New PDF:** [How it works](guides/how-it-works.pdf) explains the whole platform in 8 pages, in simple words. It is made from `guides/how-it-works.html`; the command is at the top of that file.
- **New look of the staff portal:** the menu is a sidebar on the left, in groups, with numbers for what waits. On top are a search for people, requests and loans, the platform date and who is logged in. Pages show more on one screen, and it works on small screens.
- **Theme and layout:** the app and the portal share the theme, but no longer the page layout.
- **Step 14:** A [main README](../README.md) for new people, a 10-minute [demo script](DEMO_SCRIPT.md), and guides with pictures for borrowers, lenders and staff.
- **Step 14:** Two buttons on the Demo tools page: "Prepare Maya's loan" and "Let the other lenders act". One person with one phone can now show everything.
- **Step 14:** [What is mock](WHAT_IS_MOCK.md) and [Before going live](BEFORE_GOING_LIVE.md).
- **Step 14:** Tests take all 19 demo people from the sign-up to the end of their story, and do the demo script twice in a row.
- **Step 14:** Corrected: `send_outbox --watch` could stop when "Reset demo" ran at the same moment.
- **Step 14:** Corrected: when the demo started on the 29th to 31st, "Next month" fell behind the due dates, and people who pay on time stopped paying.
- **Step 14:** Tests no longer depend on the day they run.
- **Step 14:** Amounts in texts always have two decimals or none: NPR 2,197.90, not NPR 2,197.9.
- **Step 14:** All feature pages checked against the code. Pages 02, 05, 06, 07, 11, 15 to 18, 20 and 21 corrected.
- **Step 13:** New first page for staff, "Dashboard": running loans, money lent, on-time share, late loans by group, losses, and the time to find all lenders.
- **Step 13:** A daily check compares every loan, both escrow accounts and the waiting changes with Mifos. It runs by itself, or with "Check now".
- **Step 13:** "How our loans are doing" in the app: late loans and losses of the whole platform, for everyone to see, also for each past month.
- **Step 13:** Complaints: sent in the app, answered by staff, with a last day to answer.
- **Step 13:** Downloads for a spreadsheet: loans, transfers and the audit log, without names or phone numbers.
- **Step 13:** New settings "Days to answer a complaint" (7) and "Minutes before a change that waits for Mifos counts as stuck" (60).
- **Step 12:** Late days are counted every day. A loan becomes Late, and Defaulted after more than 90 days.
- **Step 12:** Polite reminders to a late borrower, once a week, only in the app. Honest messages to the lenders.
- **Step 12:** New page "Late loans" for staff: 1 to 30, 31 to 90 and more than 90 days, and what was written off.
- **Step 12:** Writing a loan off needs two staff members. The loss is recorded in Mifos and for each lender. "Lost" in "My earnings" shows it.
- **Step 12:** Money that comes after default or after a write-off is still shared out among the lenders.
- **Step 12:** A borrower with a late loan here is declined for a new one (rule R11).
- **Step 12:** New settings "Days between two reminders to a late borrower" (7) and "Days late in the first group for staff" (30).
- **Step 11:** "My loans" in the app: the next instalment, "Pay now", all instalments and what was paid. A reminder before the due date and on the day.
- **Step 11:** Each payment is divided among the lenders to the paisa and paid out at once. After the last one the loan is closed, here and in Mifos.
- **Step 11:** "My earnings" for lenders: lent, received, interest, still to come, late and lost.
- **Step 11:** Paying everything back early, with interest only up to that day. New agreements say so.
- **Step 11:** The "Escrow" page also shows Borrowers' escrow, and lenders who could not be paid.
- **Step 11:** New setting "Days before the due date to remind the borrower" (3).
- **Step 11:** Money that is paid back no longer counts towards the limits. Closed loans count in the credit rules.
- **Step 11:** Demo borrowers pay by themselves when the demo clock moves, as their story says.
- **Step 10:** After the last signature the borrower pays the platform fee from the wallet (mock), and each lender sends their share from the bank (mock).
- **Step 10:** When all shares are in, the borrower is paid and the loan starts. Mifos gets every deposit and withdrawal, and the loan itself.
- **Step 10:** If a transfer fails or comes too late, everyone gets their money back, also the fee.
- **Step 10:** New page "Escrow" for Finance: our balance beside the one in Mifos, all transfers, refunds that failed, and a warning when money stays too long.
- **Step 10:** New setting "Days to pay the fee, and then to send the money" (2).
- **Step 10:** Lent and owed money counts towards the limits.
- **Step 10:** `load_demo` also sets up the mock Mifos. Run it once if you already had demo people.
- **Step 9:** One agreement for each full loan: a PDF in English and Nepali, with every lender's share and every payment. "Sample, not reviewed by a lawyer".
- **Step 9:** The borrower and all lenders read and sign it in the app with a code (mock). Lenders know each other only as "Lender 2", "Lender 3".
- **Step 9:** A fingerprint shows if the file was changed. Then nobody can sign it.
- **Step 9:** A loan moves on to funding only after the last signature.
- **Step 9:** New setting "Days to sign the agreement" (3). A reminder each day, then the loan ends and all pledges go back.
- **Step 9:** Staff see the signatures and open the agreement on the page of a request. The audit log records it.
- **Step 9:** `send_outbox --watch` now also sends reminders and ends what is over.
- **Step 8:** "Find loans" in the app: approved loans with grade, the reasons for it, and a filter. Lenders see only the first name of a borrower.
- **Step 8:** Lenders pledge part of a loan after a clear warning. No money moves. "My pledges" shows them, and cancels them until the loan is full.
- **Step 8:** An open lend request suggests loans that fit, and shows what is left of it.
- **Step 8:** A full loan is ready for signing. A loan that is not full after 7 days ends, and all amounts go back.
- **Step 8:** Borrowers see how much is promised, and read what lenders will see before they send a request. A purpose with a phone or ID number is refused.
- **Step 8:** Pledges are on the staff page of a request. New messages when a loan is full or does not happen.
- **Step 8:** Used-up lend requests still count towards the total lending limit.

## 2026-12-23

- **Step 7:** "Requests" in the portal: staff approve, approve less, ask a question or decline, only for requests that need a person.
- **Step 7:** Users answer questions from staff in the app, and can add photos and PDFs. The audit log records who opens a file.
- **Step 7:** "Messages" in the app: what staff decided or asked, in English or Nepali.
- **Step 7:** Staff cannot approve grade D, more than NPR 50,000 without credit history, or on a credit check that is out of date.
- **Step 7:** Sending several files at once is now compared correctly when a request is repeated.
- **Step 6:** Borrow requests in the app: see the cost first, then get an answer with reasons in English or Nepali.
- **Step 6:** Lend requests in the app, with five checks. No money moves.
- **Step 6:** "My requests" in the app: where each request is, and a way to cancel it.
- **Step 6:** New setting "Most open borrow requests one person can have". It starts at 1.
- **Step 6:** The app shows dates in both calendars, AD and BS.
- **Step 6:** A user with a borrow or lend request can only be deactivated. "Reset demo" removes the requests of demo people.
- **Step 5:** The credit decision engine: 25 rules with versions, points, grade, rate, limit and reasons. Every decision is saved with all it was based on and can never be changed.
- **Step 5:** Added the "Rules" page. One Admin asks for a change and another approves it, after seeing what it does to the demo borrowers.
- **Step 5:** Added "Try a person": all 25 results for a demo borrower, without saving anything.
- **Step 5:** The reasons people read now take their numbers from the limits in force.
- **Step 5:** A user with a credit decision can no longer be deleted, only deactivated.
- **Step 5:** `setup_mifos` creates one more product, "P2P Preview". Run it again if you use the real Mifos.
- **Step 5:** "Reset demo" also brings back the first rules and removes the decisions of demo people.
- **Step 4:** The sign-up compares the National ID details with a register (mock), after the user agrees. New messages in the app in English and Nepali.
- **Step 4:** Mocks for the credit bureau, income, bank, wallet and SMS codes. Every check of a person needs a saved consent and is recorded.
- **Step 4:** 319 demo people. New command `load_demo`.
- **Step 4:** Added the "Demo tools" page: move the date here and in Mifos, make a service fail on purpose, and reset the demo.
- **Step 4:** Each user now gets their own ID number from the card-reading mock. Before, everyone had the same one.
- **Step 3:** Approving a user creates a customer in Mifos. The user's page shows the number.
- **Step 3:** Mifos follows changes of name and phone. Deleting a user wipes both there and closes the customer.
- **Step 3:** New command `create_mifos_customers` for users approved earlier.
- **Step 2:** Mifos 1.16.1 runs in Docker, with its web app. `MIFOS_MODE` chooses the real one or a mock; the mock is the default.
- **Step 2:** New commands: `setup_mifos` (one-time setup, safe to repeat) and `send_outbox` (sends waiting changes).
- **Step 2:** Added the outbox: changes for Mifos wait safely while it is down and arrive once.
- **Step 2:** Added the "Mifos status" page. Finance now has a page.
- **Step 2:** The loan limits and highest rate in Mifos follow our settings.
- **Step 1:** Moved the database from SQLite to PostgreSQL.
- **Step 1:** Added six roles. Staff work only on the web, borrowers and lenders only in the app.
- **Step 1:** Added the settings page with the scenario switch, and an audit log nobody can change.
- **Step 1:** One error format in the API, safe repeats with `Idempotency-Key`, and a fuller API reference.
- **Step 1:** "Demo" on every web page and app screen. New command `docs_check`.
- **Step 1:** Corrected mistakes in the step 0 pages: login messages, new-phone steps, `env.example`, the welcome page, and test counts.
- **Step 0:** Wrote `docs/CURRENT_STATE.md`, `docs/README.md`, `docs/CHANGELOG.md`. Added feature pages for onboarding, user approval, and account login. Marked step 0 done in `docs/BUILD_STEPS.md`. No application code changed.
- **Before step 0:** Registration (KYC onboarding), user approval portal, and password login were built and all 108 backend tests and 31 mobile tests pass.
