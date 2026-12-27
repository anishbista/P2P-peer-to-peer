# Mifos connection and outbox

**Status:** Done
**Last updated:** 2026-12-25
**Used by:** Finance, Admin
**Where:** Staff web portal, "Mifos" in the menu

## What it does

Mifos is ready-made banking software. It keeps the loan accounts, works out the instalments and interest, and keeps the books of the two escrow accounts. This feature connects our platform to it. The "Mifos status" page shows if Mifos answers and which changes still have to reach it.

## How to use it

**See if all is well:** open "Mifos". "Connected" and "Everything has been sent." mean there is nothing to do.

**Send a refused change again**
1. Find it under "Not sent yet" and read "Last problem".
2. Have the cause corrected.
3. Click "Try again". The change is sent within a few seconds.

**Start the real Mifos (developers)**
1. `docker compose -f infra/docker-compose.mifos.yml up -d --wait`. The first start takes a minute or more. Mifos needs about 1.3 GB of free memory.
2. In `backend/`: `MIFOS_MODE=live uv run python manage.py setup_mifos`. It creates what is missing, so it can be run again at any time.
3. Start the server and the sender with the same setting, each in its own window: `MIFOS_MODE=live uv run python manage.py runserver` and `MIFOS_MODE=live uv run python manage.py send_outbox --watch`.
4. To look at the books, open http://localhost:4200 (Mifos web app). First open https://localhost:8443 once and accept the certificate warning. Login: `mifos` / `password`.
5. To not type `MIFOS_MODE=live` each time: put the line `MIFOS_MODE=live` in a file named `.env` in the main folder of the project, and start both programs again. Django reads the file only when it starts.
6. To stop: `docker compose -f infra/docker-compose.mifos.yml stop`.

## The rules

- A change for Mifos is saved first in a waiting list, the **outbox**, together with our own change. Both are saved, or neither.
- Each change has its own key. Mifos never does the same key twice, so a repeat is safe.
- **No answer:** the change is sent again after 10 seconds, then 20, then 40, and so on, up to 15 minutes. It never gives up.
- **Mifos says no:** the change stops and waits for staff.
- Changes to one escrow account, or about one user, are sent in order. If one is refused, the later ones for the same account or user wait too.
- The outbox never holds a name or phone number, only the user's number.
- Only Mifos works out a schedule. The one exception is the mock.
- The loan product in Mifos follows four settings: "Smallest loan" (only as its suggested amount), "Shortest loan in months", "Longest loan in months" and "Highest yearly interest rate". Changing one, or the scenario, puts a change in the outbox.

## What happens behind the scenes

`setup_mifos` creates one of each: the currency NPR, the loan product "P2P Personal Loan", the loan product "P2P Preview", the savings product "Escrow", the client "P2P Escrow Trustee", and its two accounts (lenders' escrow and borrowers' escrow). A small program, `send_outbox`, looks at the outbox every 5 seconds and sends what is due. Each "Try again" is written in the audit log. The outbox also creates and updates [customers](09-mifos-customers.md). [Credit decisions](12-credit-decisions.md) use the schedule. [Funding and payout](18-funding-and-payout.md) books the money in escrow and opens the loans. [Repayment](19-repayment.md) books each instalment and closes the loans. [Late loans](20-late-loans.md) records write-offs, and money that comes after one.

"P2P Preview" is only for working out instalments and never holds a loan. It has no limits of its own, because Mifos refuses to calculate a loan outside the limits of its product. Our own rules check the limits and can then say what is wrong.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Mifos with `MIFOS_MODE=live` | Real software, with demo data |
| Mifos with `MIFOS_MODE=mock` (used when nothing is set) | Mock. It gives the same instalments as the real one in every loan we compared |
| Outbox and status page | Real |

The page says which one is in use, beside "Kind". The mock and the real Mifos do not share records, so do not switch halfway through a demo.

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "Mifos does not answer." | It is stopped or still starting | Start it. Waiting changes are sent by themselves |
| "nothing is sending them" | `send_outbox` is not running | Ask a developer to start it. With `--watch` it also sends reminders to users and ends what is over |
| "Refused" | Mifos said no; the reason is under "Last problem" | Correct the cause, then "Try again" |
| "This change has already been sent." | Someone else was faster | Nothing |
| "Mifos is not set up yet. Run setup_mifos first." | The one-time setup was not run | Ask a developer to run `setup_mifos` |

## Try it with a demo person

No demo person is needed. In `backend/`, run `uv run python manage.py setup_mifos`. Switch the scenario on the "Settings" page and open "Mifos": one change, "Loan limits and highest rate", is waiting. Run `uv run python manage.py send_outbox` and reload the page: it is sent. To see the mock fail, choose a failure for Mifos on the [Demo tools](11-demo-tools.md) page.

## For developers

- Code: `backend/integrations/` (`services.py`, `mifos/interface.py`, `mifos/live.py`, `mifos/mock.py`), `backend/core/clock.py`, `infra/docker-compose.mifos.yml`
- To send a change: call `queue_escrow_move` (or `enqueue` for a new action) inside your transaction. Never call the client's `apply` yourself
- Mifos remembers a refused key and repeats its "no". The outbox then adds 1 to the number at the end of the key
- Tests: `backend/integrations/tests/`, `backend/portal/tests/test_mifos.py`. They need no Mifos
- Settings used: `min_loan_amount`, `min_term_months`, `max_term_months`, `max_rate_pct`; environment: `MIFOS_*` in `env.example`

## Changes

- 2026-12-25: `MIFOS_MODE` can be set once, in the `.env` file.
- 2026-12-24: Instalments, early closing and its amount (step 11).
- 2026-12-24: The outbox also carries escrow entries and loans (step 10).
- 2026-12-23: The date in Mifos can be moved, and its failures are chosen on the Demo tools page (step 4).
- 2026-12-23: The outbox carries customers too (step 3).
- 2026-12-23: Built in step 2.
