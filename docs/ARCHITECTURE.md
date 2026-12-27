# Architecture

## How this repo differs

The rest of this page came with the kit and uses its suggested names. Where it disagrees with this table, **this table is right**.

| Topic | The page below says | This repo |
| --- | --- | --- |
| Sign-up and ID check | In `accounts`, tables `KycCase` and `Consent` | In `registration`: `Application` and its detail tables. `accounts` holds only password login |
| User approval | In `accounts` | `registration/services.py`, with its pages in `portal` |
| Staff web pages | App `console` | App `portal`, under `/portal/` |
| API address | `/api/v1/...` | `/api/...` |
| API errors | `code`, `message`, `field` | `code`, `detail`, `field` |
| Network calls in Flutter | Dio | `http`, through `core/api/api_client.dart` |
| User status values | `APPROVED` | `approved`. Convert it when collecting facts for the CDE, or rule R01 declines everyone |
| Existing mocks (SMS, ID reading, face check) | In `integrations` | Reading cards and the face check are in `registration/providers.py`, which gets SMS codes and ID numbers from `integrations`. All other services are in `integrations/outside/` |
| Django database | PostgreSQL | PostgreSQL 18 from `infra/docker-compose.yml`, on port 5433 |
| Roles | A field on the user | Django groups. Read them with `core.services.roles_of` or `has_role` |
| Audit log of personal details | Old and new value | Only the names of the changed fields, because a line can never be deleted |
| Command that checks the pages | `docs-check` | `manage.py docs_check` |
| Working without Docker | `MIFOS_MODE=mock` is enough | Mifos is not needed, but PostgreSQL must be running, in Docker or installed |
| Timed jobs and the outbox | Celery with Redis | `manage.py send_outbox --watch`, a small loop. The work is in `integrations.services.send_outbox` and `agreements.services.daily_work`, so Celery could call it later |
| Loan product limits in Mifos | 3 to 36 instalments, rate from settings | All from settings, and kept in step through the outbox |
| Mifos idempotency header | The docs spell it `Idemptency-Key` | 1.16.1 uses `Idempotency-Key`. The compose file sets it anyway |
| Mifos details found while testing | Not mentioned | A schedule preview needs a client (we use the trustee). Escrow moves need a payment type ("Money Transfer") |
| Tables of `integrations` | OutboxItem, ServiceCall | OutboxItem, MifosCustomer, Consent, ServiceCall, and the tables of the mocks (names start with `Mock`) |
| Demo people, clock buttons, reset, helpers for a presentation | Not named | App `demo`. The date itself is in `core` (`DemoClock`, `core.clock.today()`) |
| Kiran's status | `REJECTED` in the seed file | `in_progress`: he is stopped in step 5 of the sign-up and never submits. Rule R01 declines both |
| Our id on a Mifos client | User UUID | `user-<number>`, because our users have plain numbers. The audit log uses the same number |
| Calls about a client | Only `POST clients`, at approval | Also `PUT` when the name or phone changes, and `close` when the user is deleted. Mifos refuses a phone number that another client has |
| CDE rules | Staff change a rule | A change is a full new `RuleSet`, waiting for another Admin. The request and the version are the same row |
| Schedule previews in Mifos | On the loan product | On a second product, "P2P Preview", without limits. Mifos refuses a preview outside the limits of its product, and the CDE must be able to explain such a loan |
| No answer from a service | Not mentioned | The CDE makes no decision. "If data is missing" in the rules is for a service that answers but does not know |
| `ApprovalTask` in `los` | A table for the staff queue | Not needed: the queue is every request with status `IN_REVIEW`. Questions from staff are in `Question` |
| Addresses to answer staff | `.../answer` and `.../documents` | One address, `.../answer/`, takes the text and the files together, so an answer is never saved without its files |
| A credit check that is out of date | Older than `decision_valid_days` | Also when it was made in the other scenario. Staff run it again with a button and then decide on the new result |
| Grade D | `CDE_RULES.md`: not accepted | Staff cannot approve it either |
| `notify` | App messages and mock SMS | Messages in the app only |
| Address of a decision | `GET borrow-requests/{id}/decision` | Part of `GET borrow-requests/{id}/`: grade, reasons and limit. Points and rule results stay with staff |
| Extra addresses for requests | Not mentioned | `.../limits/` (what this person may ask for), `.../my-limit/` (their score and limit, after they agree to the check) and `.../{id}/retry/` (finish the checks after an outage) |
| History of a request | StatusChange | One table for both kinds. The audit log gets a line too |
| Dates in BS | In the app | `core/format/dates.dart`, with the package `nepali_utils` 3.0.8. Version 4 needs a newer Flutter. The web still shows AD only |
| Cancelling a pledge | `DELETE pledges/{id}` | `POST .../pledges/{id}/cancel/`, like the other cancel addresses |
| A listing | Not said | Has no status: the borrow request has it. It has its own id, so lenders never see the id of the request. `market` follows the LOS through the signal `los.signals.request_moved` |
| "Reasons" that lenders see | Not said | The points rules as Strong, Fair, Weak or Nothing known, never a number |
| Listings and pledges in the web console | A page | On the page of each request |
| Names in the agreement | "Every party", and other lenders as "Lender 2" | One file for everyone, so lenders are only numbers in it and the borrower a first name. The app tells each lender their number |
| Signing | `POST agreements/{id}/sign` | Also `.../file/` (the PDF, only for its signers) and `.../code/`. No Idempotency-Key: repeating it changes nothing, and the key would forget wrong codes |
| BS dates on the server | Not said | Our own table, `seed/bs_calendar.json`, equal to the app's package. A Python package we tried differs from the app from 2084 BS on |
| Showing a PDF in the app | Not said | Package `pdfx`, version 2.9.2 |
| When the fee is paid | Not said | Before the lenders send, so no money waits in escrow for it. It goes back if the loan does not happen |
| Time to pay | One day in escrow | Also `funding_days` for the fee, and again for the shares |
| `LenderShare`, `MoneyMove`, `BankMessage` | In `money` | The same. `Loan` and `Instalment` are in `loans` |
| Loan in Mifos | One step after the payout | Three outbox items (create, approve, disburse) in the borrower's group, so the customer exists first |
| Address to pay | `POST pledges/{id}/pay` | The same, and `POST borrow-requests/{id}/pay-fee/` for the fee |
| Addresses to pay back | `POST loans/{id}/pay` | Also `GET` and `POST loans/{id}/payoff/`: what closing the loan costs today, and doing it. `lender/portfolio/{pledge id}/` is one loan of a lender |
| Paying back early | "Using the amount Mifos gives" | The `foreclosure` of Mifos: interest up to today. Its `prepayLoan` asks for the interest of all months |
| `money` | LenderShare, MoneyMove, BankMessage | Also `Repayment`, and `LenderPart` for how one was divided |
| Leftover paisa | Largest remainders of each instalment | The remainders are counted from the first payment on, so everyone ends with exactly their share |
| Platform fee | A mock wallet payment | From the user's bank account, as every payment. The wallet mock is kept, unused |
| Bank account of a user | Not named | App `payment_accounts`, asked for at the first payment. A wallet would be another `kind` in it |
| `recovery` | LateCase, LossRecord | `WriteOff` (one asks, another decides) and `LossRecord`. No LateCase: the late days follow from the instalments, and the history is in the audit log |
| Caught up after a default | Not said | The loan stays `DEFAULTED` until it is paid in full or written off |
| Money after a write-off | Not said | The same instalments, sent to Mifos as `recoverypayment`. The loan stays `WRITTEN_OFF`, as in Mifos |
| Dashboard and daily check | Under "Staff web console" and Mifos, without an app | App `reports`: tables `DailyCheck` and `MonthlyFigure`. Also the public figures and the CSV files |
| Complaints | `POST complaints`, without an app | App `complaints`: one text and one answer, no files. `GET` and `POST complaints/`, `GET complaints/{id}/` |
| Public figures | Not said | `GET platform-figures/`, without a sign-in |
| List of settings | `.env.example` | `env.example`, because `.env.*` is git-ignored |

## 1. The big picture

```mermaid
flowchart TB
  subgraph clients[Who uses it]
    M["Flutter mobile app<br/>Borrowers and lenders"]
    W["Django web console<br/>Staff only"]
  end
  subgraph django[Django: the P2P platform]
    A["Accounts and approval<br/>already built"]
    L["LOS: borrow and lend requests<br/>approval only when needed"]
    C["CDE: decision engine<br/>up to 25 rules"]
    K[Marketplace and pledges]
    G[Agreements and signing]
    N[Money and lender shares]
    R[Late loans and recovery]
    S[Settings, audit log, demo clock]
  end
  O[Outbox: sends each action once, retries]
  X["Adapters: one socket per outside service"]
  F["Mifos / Apache Fineract<br/>Core banking, real software"]
  Y["Mock services<br/>Credit bureau, National ID, bank,<br/>wallet, income, SMS"]
  D[(PostgreSQL for Django)]
  E[(PostgreSQL for Mifos)]
  M -->|REST API| django
  W -->|HTML pages| django
  django --> D
  django --> O --> F --> E
  django --> X --> Y
```

Mifos is the only outside system that is real in the demo. Everything else is a mock.

### Why Django and Mifos both exist

Mifos is good at banking: loan accounts, instalments, interest and account balances. It does not know what a lender, a pledge or a marketplace is. As of September 2025 its developers confirmed that one loan **cannot have two owners**. P2P needs many lenders per loan, so Django keeps that part.

| Job | Owner |
| --- | --- |
| Sign-up, ID check, user approval | Django (built) |
| Customer record used for banking | Mifos client, created after approval |
| Borrow and lend requests, documents, approvals | Django, LOS module |
| Decision and score | Django, CDE module |
| Listing, pledges, agreement | Django |
| Instalment schedule and interest | **Mifos** |
| Loan balance and repayments | **Mifos** |
| Two escrow account balances | **Mifos** (savings accounts) |
| Each lender's share of each repayment | Django |
| Staff screens, reports, audit log | Django |

If both hold the same number, the owner in this table is right and the other is only a copy.

## 2. Django modules

Keep the names already in the repo. These are the suggested names for new ones.

| App | What it does | Main tables |
| --- | --- | --- |
| `accounts` | Users, roles, ID check, approval, consent (built) | User, KycCase, Consent |
| `core` | Settings, audit log, demo clock | PlatformSetting, AuditLog, DemoClock |
| `integrations` | Mifos, bureau, ID, bank, wallet, income, SMS | OutboxItem, ServiceCall |
| `cde` | Rules, versions, decisions | RuleSet, Rule, Decision |
| `los` | Borrow and lend requests, approvals, staff queue | BorrowRequest, LendRequest, RequestDocument, ApprovalTask, StatusChange |
| `loans` | The loan after payout | Loan, Instalment (copy from Mifos) |
| `market` | Listings and pledges | Listing, Pledge |
| `agreements` | PDF contract and signatures | Agreement, Signature |
| `money` | Funding, payout, splitting repayments | LenderShare, MoneyMove, BankMessage |
| `recovery` | Late days, default, loss | LateCase, LossRecord |
| `notify` | App messages and mock SMS | Notification |
| `console` | Staff web pages | none |

## 3. From request to closed loan

There are two halves, and they never overlap.

1. **LOS: before the money moves.** Borrow and lend requests, checks, approvals, listing, signing and funding. All statuses and approval rules are in `docs/LOS.md`.
2. **Loan: after the borrower is paid.** Mifos keeps the account, and the `loans` app follows it.

```mermaid
stateDiagram-v2
  [*] --> ACTIVE: LOS pays out
  ACTIVE --> LATE: instalment missed
  LATE --> ACTIVE: caught up
  LATE --> DEFAULTED: over 90 days late
  DEFAULTED --> WRITTEN_OFF: staff close it
  DEFAULTED --> CLOSED: paid in full
  ACTIVE --> CLOSED: fully repaid
```

A borrow request and its loan share one UUID, so they are easy to follow from start to finish.

**Money timing.** Lenders pledge first and pay only in `FUNDING`. Money must leave escrow within one day of arriving. If one lender's transfer fails, refund the others the same day or the next.

## 4. How money moves

The bank is a mock. The books are real entries in Mifos.

1. **Fund.** Each lender's bank sends money to **Lenders' escrow**. The bank sends us a message. We record it in Mifos as a deposit.
2. **Pay out.** When all shares are in, the bank pays the borrower. We record a withdrawal from Lenders' escrow, then create, approve and disburse the loan in Mifos. A loan that never gets funded never reaches Mifos.
3. **Repay.** The borrower pays an instalment into **Borrowers' escrow**. We record a deposit, and a repayment on the Mifos loan.
4. **Share out.** Django splits the instalment by share. The bank pays each lender. We record one withdrawal per lender.

The platform fee is a separate mock wallet payment by the borrower. It never comes out of escrow.

### Splitting to the paisa

Eight lenders with equal shares of a Rs 17,583.18 instalment should each get 2,197.8975. Six get 2,197.90 and two get 2,197.89, which adds up exactly. Split principal and interest separately, using the same rule.

## 5. Mifos setup

Use the current release, **1.16.1** (October 2026), with PostgreSQL. MySQL and MariaDB are being phased out.

- Do not use the Docker image tag `latest` without checking it. It has been a development build. Build from the release tag, or pin a fixed version.
- API base: `https://localhost:8443/fineract-provider/api/v1/`. API explorer: `/fineract-provider/swagger-ui/index.html`.
- Test login: `mifos` / `password`, with header `Fineract-Platform-TenantId: default`. Change it outside your own machine.
- The local certificate is self-signed. Turn off the certificate check only when `DEBUG=True`.
- The Mifos web app is for developers and finance staff to look at the books. Users never see it.

### One-time setup (a Django command, safe to run twice)

| Item in Mifos | Values |
| --- | --- |
| Currency | NPR, 2 decimals |
| Loan product "P2P Personal Loan" | Interest on the falling balance, equal monthly instalments, interest worked out per repayment period, 30-day months, 360-day year, 3 to 36 instalments, rate from settings |
| Loan product "P2P Preview" | The same, without limits. Only for schedule previews |
| Savings product "Escrow" | 0% interest, no fees |
| Client "P2P Escrow Trustee" | Holds the two savings accounts: Lenders' escrow and Borrowers' escrow |
| Accounting rule on both products | None, for the demo. The loans belong to lenders, so an accountant must decide how a live platform records them |

Get the exact field codes from `loanproducts/template` and `savingsproducts/template`. Do not guess them.

### What we send to Mifos

| When | Call | Our reference (externalId or note) |
| --- | --- | --- |
| Staff approve a user | `POST clients` | User UUID |
| Borrower previews a loan | `POST loans?command=calculateLoanSchedule` | none, nothing is saved |
| A lender's money arrives | `savingsaccounts/{id}/transactions?command=deposit` | MoneyMove UUID |
| Borrower has been paid | `...?command=withdrawal`, then `POST loans`, `loans/{id}?command=approve`, `loans/{id}?command=disburse` | MoneyMove UUID, and loan UUID on the loan |
| Instalment paid | `...?command=deposit`, then `loans/{id}/transactions?command=repayment` | MoneyMove UUID |
| Lender paid | `savingsaccounts/{id}/transactions?command=withdrawal` | MoneyMove UUID |
| Loan written off | `loans/{id}/transactions?command=writeoff` | Loan UUID |

### Things that catch people out

- Every request with a date needs `dateFormat` and `locale`. Dates come back as lists, such as `[2026, 12, 23]`.
- Send a unique idempotency key with every change, so a retry is safe. The 1.16.1 docs show the default header name spelled `Idemptency-Key`. Check `fineract.idempotency-key-header-name` in your version and set it yourself.
- Mifos has its own "today", called the business date. When the demo clock moves, move that date too (`POST businessdate`, after switching the feature on), then run the end-of-day job `LOAN_CLOSE_OF_BUSINESS`.
- `MIFOS_MODE=mock` must work, so tests and mobile work run without Docker.

## 6. Mock services

| Service | Normal answer | Failures to offer |
| --- | --- | --- |
| Credit bureau | Score 60 to 960, history, loans, late days, blacklist | No history, blacklisted, no reply |
| National ID | Name and birth date match | Mismatch, not found, already used |
| Bank and escrow | Transfer done, then a message to us | Failed, late message, same message twice |
| Wallet | Paid | Cancelled, paid twice |
| Income | Monthly income, months in work | Not confirmed |
| SMS and signing code | Code accepted | Wrong code, expired code |

The **demo clock** moves the whole system forward by a day or a month. All code asks `core.clock.today()` for the date and never asks the computer directly.

## 7. Mobile app (Flutter)

One app. The user picks Borrow or Lend, and may have both roles, but can never lend to themselves.

| Area | Screens |
| --- | --- |
| Shared | Welcome, sign up and ID check (built), home, notifications, profile, help and complaints |
| Borrow | Borrow request, instalment preview, decision with reasons, my listing, sign agreement, my loan and schedule, pay instalment |
| Lend | Lend request, suggested loans, browse, loan details with grade and risk warning, pledge, my pledges, sign, send money, my earnings and losses |

Use Riverpod for state, Dio for network calls, and secure storage for login tokens. Support English and Nepali, and show dates in both AD and BS.

### API (all under `/api/v1/`)

| Path | Use |
| --- | --- |
| `POST borrow-requests/preview` | Instalment amount and schedule |
| `POST borrow-requests`, `GET borrow-requests`, `GET borrow-requests/{id}` | Ask to borrow and follow it |
| `GET borrow-requests/{id}/decision` | Result, grade, reasons |
| `POST lend-requests`, `GET lend-requests`, `GET lend-requests/{id}/matches` | Ask to lend, and see suggested loans |
| `POST {borrow or lend}-requests/{id}/cancel`, `.../answer`, `.../documents` | Cancel, answer staff, add a file |
| `GET listings`, `GET listings/{id}` | Browse |
| `POST listings/{id}/pledges`, `DELETE pledges/{id}` | Pledge, or cancel before signing |
| `GET agreements/{id}`, `POST agreements/{id}/sign` | Read and sign with a code |
| `POST pledges/{id}/pay`, `POST loans/{id}/pay` | Send money (mock) |
| `GET loans`, `GET loans/{id}` | My loans and schedule |
| `GET lender/portfolio` | Earnings, late loans, losses |
| `GET notifications`, `POST complaints` | Messages and complaints |

Every `POST` that creates something or moves money needs an `Idempotency-Key` header. Errors look the same everywhere: `{"code": "...", "message": "plain words", "field": null}`.

## 8. Staff web console (Django)

| Page | Who |
| --- | --- |
| User approval (built) | Reviewer |
| Requests waiting (borrow and lend), with the reason each needs a person | Reviewer |
| Loans, listings, pledges | Reviewer, Finance |
| Escrow, payouts, failed transfers, daily check | Finance |
| Late loans, defaults, complaints | Reviewer, Finance |
| CDE rules and "try a person" test page | Admin |
| Limits and scenario switch | Admin |
| Demo clock and mock failures | Admin |
| Audit log | Admin, Auditor (read only) |

Two different people are needed to change a CDE rule or to write off a loan: one asks, another approves.

## 9. LOS (loan origination system)

The LOS is the Django app that moves a request through its stages. It calls the CDE for a decision, asks staff only when needed, then calls the marketplace, agreements and money apps in turn. Full details: `docs/LOS.md`.

**Why it is not separate software:** Apache's own Fineract LOS was still a proof of concept in December 2026. A small app inside Django is quicker, and it can handle lend requests as well as borrow requests.

## 10. Folder layout

```
backend/      Django project, apps from section 2, tests
mobile/       Flutter app
infra/        docker-compose files, Mifos setup
seed/         settings, CDE rules, demo people
docs/         this file, build steps, one page per feature
```

## 11. Technology

Use these, and ask before adding anything else. If the repo already uses a different tool for the same job, keep it.

| Job | Tool |
| --- | --- |
| Backend and staff web console | Django with templates, a little HTMX |
| Mobile API | Django REST Framework, token login |
| Mobile app | Flutter, Riverpod, Dio, secure storage |
| Core banking | Mifos X on Apache Fineract 1.16.1 |
| Databases | PostgreSQL, one for Django and one for Mifos |
| Timed jobs and the outbox | Celery with Redis |
| Agreement PDF | WeasyPrint, with a Devanagari font |
| Tests | pytest for Django, flutter_test for mobile |
| Local setup | Docker Compose |

No blockchain, machine learning or microservices.
