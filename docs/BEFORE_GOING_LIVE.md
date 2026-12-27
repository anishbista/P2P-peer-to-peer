# Before going live

What must happen before real people use this with real money. Most of it is not software.

> **This is not legal advice.** The facts below come from news and public pages, read on 2026-12-24. Laws and rules change. A lawyer in Nepal must confirm every point.

## 1. May we do this at all?

**Not clearly, today.** P2P lending has no clear legal basis in Nepal yet, but the government wants to give it one.

| When | What happened | Source |
| --- | --- | --- |
| 14 May 2026 | Guidelines for a **regulatory sandbox** of Nepal Rastra Bank (NRB) take effect, says Nepal News. A sandbox is a test with real customers, under the eyes of the central bank. The Kathmandu Post still called them a draft in June | [Nepal News](https://english.nepalnews.com/s/business/everything-you-need-to-know-about-nrbs-new-regulatory-sandbox/), [Kathmandu Post](https://kathmandupost.com/money/2026/06/24/regulatory-sandbox-guidelines-aim-to-foster-nepal-fintech-innovation) |
| 20 August 2026 | The Finance Minister says P2P lending will get a clear legal foundation. He suggests a clause in the Payment and Settlement Bill, and wants it to work within this fiscal year | [Pardafas](https://english.pardafas.com/nepal-moves-to-legalise-p2p-lending-finance-minister-says/), [Clickmandu](https://english.clickmandu.com/2026/08/11017/) |
| 23 September 2026 | The House of Representatives passes the Payment and Settlement (First Amendment) Bill. **We found no report that says whether the P2P clause is in it**, or whether it is in force | [Radio Nepal](https://radionepalonline.com/en/2026/09/23/436521.html) |

**What the reports say about the sandbox:**
- A new company without a licence must first find a **licensed partner**, such as a bank.
- "Digital lending" is on the list of things to test. P2P lending is not named, neither as allowed nor as forbidden.
- A test lasts six months, and can be made longer once.
- Being accepted is **not** a licence.

**Two ways to go on**
1. Wait for the law, and then ask for a licence.
2. Ask NRB about the sandbox, together with a partner bank. This can start now.

**Ask NRB**
- Is a P2P platform allowed in the sandbox?
- Is the P2P clause in the new law? From when? Who gives the licence?
- Do lenders need any permission of their own, when they lend small amounts to many people?

## 2. Partner bank

Without a bank there is no escrow, and without escrow there is no platform.

- Two escrow accounts: one for money from lenders, one for money from borrowers. The money belongs to the customers, never to the platform.
- A message from the bank for every transfer, and a list at the end of each day to compare with.
- Who pays when a transfer goes wrong? What happens to the money if the platform closes?
- Does the bank help with the credit bureau and the sandbox?

## 3. Questions for a lawyer

**The loan**
- The Civil Code, section 478, limits interest to 10% a year ([text](https://nepallaws.com/Laws/the-national-civil-code-act-2074/part-4-laws-relating-to-property/chapter-15-provisions-relating-to-transactions/section-478-entitlement-of-creditor-to-interest-from-debtor/)). Does our **2% platform fee** count as interest? Does another limit apply to a licensed platform?
- The software has a second scenario with up to 15%. It is only for showing. It must stay off.
- Is the agreement valid with one borrower and many lenders, who know each other only by number?
- Is a code by SMS enough as a signature? Or does the Electronic Transactions Act ask for a certificate from a licensed authority?
- Who may go to court when a borrower does not pay: each lender, or the platform for all?

**People and data**
- Which consent do we need for the ID card, the selfie, the credit report and the bank data? What does the Individual Privacy Act say about biometric data?
- How long must we keep records, and when must we delete them? Today, users with loans are never deleted, only deactivated.
- May data or backups be outside Nepal?
- Which checks against money laundering are needed? The software has none beyond the ID check.

**Tax**
- Who keeps back the tax (TDS) on the interest that lenders earn, and at which rate? The software does not do it.
- Which certificate do lenders get? Is there VAT on the platform fee?

**Complaints and collection**
- Must we answer complaints within a fixed time, and who is the next place to go?
- What may we do when a borrower is late? The software sends polite messages and nothing else.

## 4. Real credit information

By its own pages, only registered members get reports from the [Credit Information Bureau](https://cibnepal.org.np/faq). Its members are the banks and financial institutions of NRB.

- Can a P2P platform become a member? If not, may a partner bank ask for us?
- What does the report really contain? Our 25 rules expect a score from 60 to 960, late days, the number of loans and the blacklist.
- Must our loans be reported to the bureau too?
- Does "Check my limit" count as an application at the bureau? Many checks in a short time make a person look worse (rule R14), so it must be the kind of check that does not count.
- **The rules were tuned on invented people.** They must be checked with real data before they decide about anyone.

## 5. Security test

- [ ] A security test by an outside company: app, portal, API and servers
- [ ] Every finding fixed and tested again
- [ ] Development mode off (`DJANGO_DEBUG=0`), `DEMO_SERVICES` not set or `0`, and a new secret key. The mocks of outside services and the Demo tools stop working then, and that is right
- [ ] New passwords for both databases and for Mifos. The ones in the project are known to everyone who has it
- [ ] `MIFOS_MODE=live`. The mock of Mifos does not switch off by itself
- [ ] HTTPS everywhere. The [demo server](HOSTING.md) has it, with secure cookies (`DJANGO_BEHIND_HTTPS=1`). A real platform also needs its own domain name, and browsers told to use only HTTPS (HSTS)
- [ ] A second step at login for staff. **There is none today**, only a password and a lock after wrong tries
- [ ] ID photos encrypted, and a rule for who may open them
- [ ] Backups every day, and a test that they can be put back
- [ ] An alarm when the daily check finds a problem. **Today it only shows on the page**
- [ ] A plan for the day something goes wrong: who decides, who tells the customers

## 6. Software that is still missing

| Missing | Why it matters |
| --- | --- |
| Live connections to SMS, ID register, bank, wallet and bureau | Only the mocks exist |
| The bank account before the credit check | The app asks for it at the first payment, but the checks of the bank account run earlier, on invented data |
| A code by SMS when a bank account is changed | Someone with a stolen phone could send the money elsewhere |
| Account numbers encrypted | They are saved as plain text today |
| Tax on interest | Lenders must pay it |
| Paying a part of an instalment, or a new payment plan | A late borrower can only pay whole instalments |
| A server set-up for real use | There is a [demo server](HOSTING.md), shared with another website, without backups |
| Watching the server, and messages when it stops | Nobody would notice at night |
| The app in the Play Store, and for iPhone | Only tried on Android |
| BS dates in the staff portal | The app has them, the portal shows only AD |

## 7. The order we suggest

1. Talk to NRB and a lawyer. Nothing else makes sense before.
2. Find a partner bank.
3. Agree on the agreement text, the fee, the tax and the consents.
4. Build the live connections, one after the other.
5. Security test, and an accountant who checks the books.
6. A small test in the sandbox: few people, small amounts, for a short time.
