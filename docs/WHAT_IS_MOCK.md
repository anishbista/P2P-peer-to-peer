# What is mock, and what would replace it

A **mock** is a stand-in: it behaves like the real service, but nobody outside is asked and nothing real happens. This page lists all of them. Last checked against the code on 2026-12-24.

The mocks of outside services work only while the setting `DEMO_SERVICES` is on. When nobody sets it, it follows development mode (`DJANGO_DEBUG`), which is on unless someone turns it off. The [demo server](HOSTING.md) has the mocks on and development mode off. With the mocks off, every one of them refuses to answer, so nobody is approved by accident with invented answers. **One exception:** the mock of Mifos does not look at this setting. For real use, `MIFOS_MODE=live` must be set by hand.

## Outside services

| Service | What the mock does | What would replace it | What must be agreed first |
| --- | --- | --- | --- |
| **SMS** | Sends nothing. Every code is `123456` | An SMS company with a Nepali sender name | A contract, a registered sender name, a price for each SMS |
| **National ID register** | Says yes to everyone except Kiran | The register of the Department of National ID and Civil Registration, or a licensed partner that may ask it | Permission to ask, for which purpose, and how the answer is kept |
| **Reading the ID card and the TDS certificate** | Invents the text from what the user typed | A text reading service (OCR) that knows Nepali cards | Where the photos are sent and kept |
| **Selfie and face check** | Always passes. The app shows what to do, but nobody checks if it was done | A face check with a real "is this a living person" test | The same, and consent for biometric data |
| **Credit bureau** | Invented scores and histories | Credit Information Bureau (Karja Suchana Kendra) | Membership. By its own pages, only registered members get reports. A partner bank may have to ask |
| **Income check** | Invented income | Bank statements, the tax office or an employer | Which proof counts, and the user's permission |
| **Bank and escrow** | Moves invented money between invented accounts. An Admin can set the [balance of a user](features/27-bank-balances.md). The two escrow accounts exist only in our books | A partner bank with two real escrow accounts, and messages for each transfer | Who owns the escrow accounts, who may move money, what happens if the platform closes |
| **Check of a user's own bank account** | Says yes to every number, unless a failure is switched on | A name check by the partner bank | Permission to ask, and an earlier moment to ask for the account: the credit check needs it |
| **Wallet** | Not used today. The mock is kept for later | A licensed payment company | A merchant contract |

## Inside the platform

| Part | Today | For real use |
| --- | --- | --- |
| **Core banking (Mifos)** | A mock is the default. The **real Mifos** also works, on your own computer and on the [demo server](HOSTING.md): `MIFOS_MODE=live`, see [Mifos connection](features/08-mifos.md) | A Mifos on a protected server, with its own passwords, backups and updates |
| **Signing** | The code from the SMS, a fingerprint of the file, and the time. Real records, but no licensed certificate | A lawyer must say if this is enough, or if a certified digital signature is needed |
| **The agreement** | Our own text, marked "Sample, not reviewed by a lawyer" | A text by a lawyer |
| **Date** | The demo clock can move it | The calendar |
| **Demo people, and the lenders who act by themselves** | 319 invented people | None. The Demo tools are off when `DEMO_SERVICES` is off |
| **Tax** | TDS on interest is **not calculated and not kept back** | Rules from a tax adviser, then software |
| **Messages** | Only inside the app | Also phone pop-ups or SMS |

## What is real

The credit rules and points, all limits, requests and staff decisions, listings and pledges, the agreement file, dividing every payment to the paisa, late days, write-offs by two people, the daily check, the audit log, roles, and the protection of records in the database.

"Real" means: the software does it. It does not mean that a bank, an auditor or a lawyer has checked it.

## For developers

- Mocks: `backend/integrations/outside/mocks.py`, `backend/registration/providers.py`, `backend/integrations/mifos/mock.py`
- Each has one interface (`backend/integrations/outside/interface.py`). A real version offers the same functions. Nothing else changes
- Settings: `OUTSIDE_MODE`, `REGISTRATION_USE_MOCKS` and `DEMO_TOOLS` follow `DEMO_SERVICES`, which follows `DJANGO_DEBUG` when it is not set. `MIFOS_MODE` is separate
