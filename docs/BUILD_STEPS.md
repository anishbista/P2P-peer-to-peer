# Build steps

Do these in order, one at a time. In Claude Code, type `/build-step 0`, then `/build-step 1`, and so on. If the command does not appear, paste this instead:

> Do step 1 in docs/BUILD_STEPS.md. Follow CLAUDE.md. Show me a short plan first and wait for my OK.

Type `/clear` between steps so each one starts fresh.

## Progress

| Step | What you get | Status |
| --- | --- | --- |
| Built before | User onboarding, user approval | Done |
| 0 | A clear picture of the code you already have | Not started |
| 1 | Foundation: roles, settings, audit log, mobile API | Not started |
| 2 | Mifos running and connected | Not started |
| 3 | Approved users become Mifos customers | Not started |
| 4 | Mock services, demo people, demo clock | Not started |
| 5 | CDE with 25 rules | Not started |
| 6 | LOS: borrow and lend requests on mobile | Not started |
| 7 | LOS: staff approval, only when needed | Not started |
| 8 | Listings and pledges | Not started |
| 9 | Agreement and signing | Not started |
| 10 | Funding and payout | Not started |
| 11 | Repayment and sharing it out | Not started |
| 12 | Late loans, default and loss | Not started |
| 13 | Staff dashboard and daily check | Not started |
| 14 | Full demo run and user guides | Not started |

---

## Step 0: Read what exists

**Why:** onboarding and approval are finished. Claude must learn them before adding anything.

**Build**
- Change no application code in this step.
- Read the whole repo. Write `docs/CURRENT_STATE.md`: apps, tables, API paths, web pages, mobile screens, how to run it, how to test it.
- Find out exactly what "approval" covers today: new users, borrow requests, lend requests, or a mix. Say which. If any request screens or approvals exist, steps 6 and 7 must reuse them.
- List every web page meant for borrowers or lenders. Users will be mobile only, so these must move or go.
- List where the code differs from `docs/ARCHITECTURE.md`, with a suggestion for each.
- Write the feature pages for onboarding and user approval.
- Create `docs/README.md` and `docs/CHANGELOG.md`.

**Done when**
- The project runs from the instructions in `CURRENT_STATE.md`.
- Existing tests have been run and the result is written down, including failures.
- Both finished features have a page a non-developer can follow.

---

## Step 1: Foundation

**Needs:** step 0

**Build**
- Switch Django from SQLite to PostgreSQL before adding any table. Put a compose file for it in `infra/`, read the connection from the environment, and list the variables in `env.example`. Ask me whether to keep the data in `db.sqlite3`.
- Roles: Borrower, Lender, Reviewer, Finance, Admin, Auditor. One person may be both borrower and lender.
- Borrowers and lenders can only use the mobile API. Staff can only use the web console. Block the other way round.
- Move or remove the user web pages listed in step 0. Ask me before you delete any.
- Platform settings loaded from `seed/platform_settings.json`, with a staff page to change them. Include the scenario switch.
- Audit log: who, what, when, old value, new value. Nobody can edit it.
- API basics: login tokens, one error format, the `Idempotency-Key` header, and an API reference page for developers.
- The small "Demo" label on every mobile screen and web page. Add it to `docs/DESIGN.md` first, so both sides match.
- A command `docs-check` that fails when an app has no page in `docs/features/`.

**Done when**
- Django runs on PostgreSQL, and all tests that passed before pass on it.
- A borrower login is refused on the staff web console, and a staff login is refused on the mobile API.
- Changing `lender_cap_per_borrower` on the web changes what the API returns, and the audit log shows who did it.
- Sending the same `POST` twice with one key creates one record.

---

## Step 2: Mifos running and connected

**Needs:** step 1

**Build**
- `infra/` files that start Mifos (Apache Fineract 1.16.1) with PostgreSQL. Do not use an unpinned `latest` image. Add the Mifos web app for looking at the books.
- `integrations/mifos/`: one interface, a live version and a mock version, chosen by `MIFOS_MODE`.
- The mock version may calculate a schedule itself. No other code may.
- The command `setup_mifos`, using the table "One-time setup" in the architecture page. Read the template endpoints for the exact codes. It must be safe to run twice.
- The outbox: each change is saved first, sent once with its key, and retried with growing pauses. Staff can see stuck items and press "Try again".
- A staff page "Mifos status": connected or not, version, business date, items waiting.

**Done when**
- `setup_mifos` run twice leaves one of each item in Mifos.
- A preview of Rs 100,000 at 10% for 12 months gives Rs 8,791.59 a month from live Mifos and from the mock, within Rs 1.
- With Mifos stopped, a change waits in the outbox. After Mifos starts again, it arrives exactly once.
- All tests pass with `MIFOS_MODE=mock` and Mifos stopped. Only PostgreSQL has to be running.

**If Mifos will not start,** stay on `MIFOS_MODE=mock`, carry on with the next steps, and come back. Nothing else is blocked.

---

## Step 3: Approved users become Mifos customers

**Needs:** step 2

**Build**
- When staff approve a user, create a Mifos client through the outbox. Use our user ID as the external ID.
- Save the Mifos client ID on the user. Show it on the staff page.
- A command that does the same for users approved before today.
- Send only what Mifos needs: name, phone, our ID. Keep ID photos and ID numbers in Django.

**Done when**
- Approving a user creates one Mifos client, even if the button is pressed twice.
- A rejected user creates nothing.
- Users approved earlier appear in Mifos after the command runs.

---

## Step 4: Mock services, demo people, demo clock

**Needs:** step 1

**Build**
- Mocks for the credit bureau, National ID, bank and escrow, wallet, income, and SMS codes, as listed in the architecture page.
- Load the people in `seed/demo_people.json`. Then generate 200 more borrowers and 100 lenders with a fixed random seed.
- A staff page to make a mock fail on purpose: no reply, failed transfer, late message, repeated message.
- The demo clock with "next day" and "next month". It moves the Mifos business date too and runs the end-of-day job.
- A consent record before each check: what was checked, why, and when the user agreed.
- Connect the National ID mock to the onboarding that exists.

**Done when**
- Each demo person returns the same data twice.
- Kiran is stopped at the ID check and no credit check is recorded for him.
- "Next month" moves the date in both Django and Mifos.
- "Reset demo" puts everything back to the start.

---

## Step 5: CDE with 25 rules

**Needs:** step 4. Read `docs/CDE_RULES.md`.

**Build**
- Load `seed/cde_rules.json` into rule tables with versions.
- One pure function: facts in, decision out. It must not call the database or any service.
- When collecting facts, turn our user status `approved` into the `APPROVED` that rule R01 expects.
- Save every decision with the facts used, each rule's result, points, grade, reasons and the rule version. Never change a saved decision.
- Refuse a 26th active rule with a clear message.
- Staff pages: see the rules, change a value, switch a rule off, and see old versions. One person asks for a change and another approves it.
- A "Try a person" page: pick a demo person and see all 25 results.

**Done when**
- All seven demo borrowers match `expected` in `seed/demo_people.json`, in both scenarios.
- Turning on a 26th rule is refused.
- Changing a rule does not change decisions already made.

---

## Step 6: LOS: borrow and lend requests on mobile

**Needs:** steps 2 and 5. Read `docs/LOS.md`.

**Build**
- The `los` app with borrow requests, lend requests, and one function that controls every status change.
- Add a label and colour for each new status to `docs/DESIGN.md`, for web and mobile.
- Change "delete user" in the portal: a user with any lending record can only be deactivated.
- **Borrow request on mobile:** amount, length in months, purpose, consent, then a preview from Mifos with the monthly amount, total interest, platform fee and yearly rate.
- Submit, run the CDE, and show the result with reasons in plain words. Show "You can borrow up to ..." when approved.
- **Lend request on mobile:** amount, lowest grade, longest loan. Say clearly that no money moves yet. Run checks L1 to L5.
- Decide the next status from the tables in `docs/LOS.md`. Send it to staff only when needed.
- "My requests" with the status of each one in plain words. The user can cancel.
- Check every limit in the API, not only in the app.

**Done when**
- All demo people get the status in the last table of `docs/LOS.md`.
- Sita asks for Rs 200,000 for 12 months and sees Rs 17,583.18 a month, a fee of Rs 4,000 and "Approved". No staff member was involved.
- Ramesh is declined with the credit score reason. After the scenario switch, he is approved.
- Anita and Laxmi see "Our team is checking your request".
- An amount over the limit is refused by the API even when the app is skipped.

---

## Step 7: LOS: staff approval, only when needed

**Needs:** step 6

**Build**
- One web page, "Requests waiting", for borrow and lend requests, oldest first. Each item says why it needs a person.
- One page per request: person, amount, documents, and all 25 rule results for a borrower or the 5 checks for a lender.
- Approve, approve a smaller amount, ask a question, or decline. A reason is required.
- When staff ask a question, the user answers in the app and can add a file.
- The settings `borrow_approval_mode` and `lend_approval_mode`: `WHEN_NEEDED` or `ALWAYS`.
- If user approval already has a review page, reuse its look and code.

**Done when**
- Sita and Prakash never appear in the queue. Nirmala, Anita, Laxmi and Nabin do, each with the right reason.
- Anita can be approved for Rs 50,000 and not for Rs 60,000.
- Nobody can approve Bikash or Kamal.
- Switching borrow requests to `ALWAYS` sends Sita's next request to staff.
- Staff cannot decide their own request.
- The user gets an app notification, and the audit log has the reason.

---

## Step 8: Listings and pledges

**Needs:** step 7

**Build**
- Approved borrow requests become listings for `listing_days`.
- A lender needs an open lend request before pledging. Each pledge uses up part of it, and gives it back if the loan does not happen.
- Suggest listings that fit the lend request. The lender confirms each one. Never pledge automatically.
- Lenders browse and filter by grade, amount and length. They see the grade, reasons, purpose, and first name only. Never the phone number, address, ID or exact income.
- A clear risk warning before each pledge: the lender can lose all of this money.
- A pledge is a promise. No money moves.
- Check on the server: cap per borrower, total cap, minimum pledge, amount left, and no lending to yourself.
- Handle two lenders taking the last part at the same moment.
- Expire listings that do not fill, and cancel their pledges.

**Done when**
- Prakash can pledge Rs 25,000 and is refused at Rs 25,001 and at Rs 30,000.
- A lender without an open lend request is asked to make one first.
- After four pledges of Rs 25,000, a Rs 100,000 lend request is used up.
- Two pledges sent together for the last Rs 25,000: one works, one is refused politely.
- Eight lenders at Rs 25,000 fill Sita's loan, and it moves to signing.

---

## Step 9: Agreement and signing

**Needs:** step 8

**Build**
- One PDF per loan: every party, each lender's share, amount, rate, schedule, fee, what happens if the borrower does not pay, and that lenders carry the loss. Add "Sample, not reviewed by a lawyer".
- English and Nepali text, with dates in AD and BS.
- Sign on mobile with a mock code. Save who, when, and a fingerprint (hash) of the exact file.
- Reminders, then expiry if someone does not sign in time.
- A lender sees their own share and other lenders as "Lender 2", "Lender 3".

**Done when**
- The shares in the PDF add up to the loan.
- Changing one letter of the file makes the fingerprint check fail.
- Funding cannot start while one signature is missing.

---

## Step 10: Funding and payout

**Needs:** step 9

**Build**
- The borrower pays the platform fee by mock wallet.
- After the last signature, each lender gets "Send Rs ... now". The mock bank moves it to Lenders' escrow and sends us a message.
- Record each arrival in Mifos as a deposit. When all have arrived, pay the borrower by mock bank.
- When the bank confirms the payout, record the withdrawal, then create, approve and disburse the loan in Mifos. Save the final schedule in Django as a copy.
- If a transfer fails, refund everyone by the next day. Staff see it on the escrow page.
- A daily job that warns if money has been in escrow for more than `escrow_max_days`.

**Done when**
- Sita's loan is active in Mifos, and Lenders' escrow is back to zero.
- Repeating a bank message changes nothing.
- When Sarita is one of the lenders, her transfer fails, the others are refunded, and escrow is zero.
- Stopping Mifos in the middle of a payout and starting it again ends with correct books.

---

## Step 11: Repayment and sharing it out

**Needs:** step 10

**Build**
- Mobile: next instalment, due date, "Pay now", and history. Reminders before the due date.
- Payment goes to Borrowers' escrow and is recorded on the loan in Mifos.
- Split principal and interest by share, to the paisa, and pay each lender by mock bank.
- Lender portfolio: lent, received, interest earned, still to come, late, lost.
- Early full repayment, using the amount Mifos gives.

**Done when**
- One instalment of Rs 17,583.18 across eight equal lenders adds up exactly, with no lender more than 1 paisa apart.
- After 12 "next month" clicks, Sita's loan is closed in Django and in Mifos.
- Lender totals equal what Sita paid.

---

## Step 12: Late loans, default and loss

**Needs:** step 11

**Build**
- A daily job that counts late days and moves loans between Active, Late and Defaulted.
- Groups for staff: 1 to 30, 31 to 90, and more than 90 days.
- Polite reminders to the borrower. No threats, and never contact family or friends.
- Honest messages to lenders when a loan is late.
- Write-off needs two staff members. It is recorded in Mifos and split across lenders by share.
- Money that arrives after default is still shared out.

**Done when**
- Maya pays three instalments and stops. Moving the clock takes her to Late, then Defaulted after 90 days.
- After write-off, the loss is Rs 75,925.71 (within Rs 1). Each of her four lenders sees about Rs 18,981.43.
- One staff member alone cannot write off a loan.

---

## Step 13: Staff dashboard and daily check

**Needs:** step 12

**Build**
- Dashboard: active loans, money lent, on-time share, late by group, loss, average time to fill a loan.
- A lender-safe public figure: late loans and losses for the whole platform, as India requires each month.
- Daily check: lender shares equal the Mifos loan balance, escrow accounts are empty when they should be, no stuck outbox items.
- Complaints: sent from mobile, answered by staff, with a due date.
- CSV export for loans, money moves and the audit log.

**Done when**
- A wrong number entered on purpose in a test database is caught by the daily check.
- The dashboard totals match a direct count in the database.

---

## Step 14: Full demo run and user guides

**Needs:** step 13

**Build**
- An automated test that runs all demo stories from sign-up to the end.
- `docs/guides/`: one short guide each for borrower, lender, and staff, with screenshots.
- `docs/DEMO_SCRIPT.md`: a 10-minute walkthrough with exact clicks and what to say.
- `docs/WHAT_IS_MOCK.md`: every mock, what would replace it, and what must be agreed first.
- `docs/BEFORE_GOING_LIVE.md`: licence or sandbox, partner bank, lawyer questions, security test, real bureau access.
- Run `/update-docs` for everything.

**Done when**
- A new person can start the project and give the demo using only the docs.
- "Reset demo" followed by the demo script works twice in a row.
- `docs-check` passes.
