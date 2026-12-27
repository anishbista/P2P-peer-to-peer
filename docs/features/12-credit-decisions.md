# Credit decisions: the CDE and its 25 rules

**Status:** Done. [Borrow requests](13-borrow-and-lend-requests.md) use it
**Last updated:** 2026-12-27
**Used by:** Admin
**Where:** Staff web portal, "Credit rules" in the menu

## What it does

The credit decision engine (CDE) answers one question: is this borrower acceptable for this loan? It looks at 25 rules and answers approve, decline, or "staff must look". It also gives points, a grade, the interest rate, a borrowing limit and the reasons.

## How to use it

**See the rules:** open "Credit rules". Each rule shows when it passes and what happens if the information is missing.

**Change a rule (needs two Admins)**
1. The first Admin clicks "Change" beside a rule, changes a number or switches the rule off, and says why.
2. The next page shows the result of each demo borrower now and with the change.
3. A second Admin signs in, opens "Credit rules", clicks "See what it does, and decide", and approves or rejects it.

**See old versions:** at the bottom of "Credit rules", click a version.

**Try a person:** click "Try a person", choose a demo borrower and a scenario, and click "Run the rules". You can also type another amount or number of months. Nothing is saved.

## The rules

- All rules and the correct demo answers are in [CDE_RULES.md](../CDE_RULES.md). Stop rules decline, review rules send the request to staff, and points rules give up to 100 points.
- Every active rule runs, even after one fails, so the person sees all reasons at once.
- 70 points or more: approve ("Points needed to approve"). 50 to 69: staff ("Points needed for a review"). Below that: decline.
- A person without a credit score is never approved automatically.
- At most 25 rules can be active ("Most active decision rules"). One more is refused.
- Some limits, such as the lowest credit score of 721 and the 50% of income, come from the [settings](05-platform-settings.md). One Admin can change those alone.
- The person who asked for a change cannot approve it, but can take it back. Only one change can wait at a time.
- A change makes a new version of all rules. Versions and decisions are never changed or deleted.
- Other open borrow requests of the same person count towards the borrowing limit and the share of income.
- A user with a decision can be deactivated, but not deleted.
- Staff cannot add a new rule on the web. That needs a developer.
- Caste, religion, ethnicity, gender, marital status and home district can never be used.

## What happens behind the scenes

First the facts are collected: identity and age from the sign-up, credit history, income and bank details from the outside services, and the instalment from Mifos at the highest rate allowed. Each check needs the person's own consent. Then the rules run on these facts. The decision is saved with the facts, the limits, the result of each rule and the version of the rules, so it can always be explained later.

If a service or Mifos does not answer, no decision is made. Nobody is declined because a computer was down.

Each request for a change, approval and rejection is written in the audit log. "Reset demo" brings the first rules back as a new version, and deletes the decisions of demo people only.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Rules, points, decisions, versions | Real |
| Credit history, income, bank details | Mock |
| Instalment | Mifos: real with `MIFOS_MODE=live`, otherwise mock |
| Late or repaid loans on this platform | Real. "Late here" is skipped for people who never had a loan here |
| Phone shared with another account | Known only for demo people. For others the rule is skipped |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "At most 25 rules can be active, and this would make 26." | The limit is reached | Switch another rule off first |
| "Another Admin must approve a change you asked for." | Safety rule | Ask a second Admin. Add one under "Staff" |
| "Another change is waiting." | One change at a time | Approve or reject that one |
| "No decision: ..." on "Try a person" | A service or Mifos does not answer | Check "Fail on purpose" on the Demo tools page, or start Mifos |
| "Mifos is not set up yet. Run setup_mifos first." | The real Mifos misses the product for previews | A developer runs `setup_mifos` again; it is safe to repeat |
| "This user has borrow or lend records, and those are never deleted." | Decisions must stay | Deactivate the user |

## Try it with a demo person

On "Try a person", choose Ramesh and the 10% legal cap: he is declined, because his credit score of 610 is below 721. Choose "cap lifted": he is approved with 72 points, grade B, at 13% interest.

## For developers

- Code: `backend/cde/` (`engine.py` is the pure decision, `rules.py` says what a rule may look like, `services.py` does the rest), pages in `backend/portal/`
- `los` calls `cde.services.decide_for(user, amount=..., term_months=..., consents=..., open_here=...)`. `open_here` holds the person's other open borrow requests. Not inside a transaction that may be undone
- The facts about loans here are in `_platform_facts`
- `seed/cde_rules.json` is loaded once, as version 1. Later changes of that file reach an existing database only through "Reset demo"
- Database triggers refuse changes to rules and decisions
- Tests: `backend/cde/tests/`, `backend/portal/tests/test_rules.py`
- Settings used: `max_active_rules`, `approve_at_points`, `review_at_points`, `max_rate_pct`, `rate_by_grade`, `min_bureau_score`, `max_burden_pct`, `review_burden_pct`, `min_monthly_income`, `min_term_months`, `max_term_months`, both borrower caps

## Changes

- 2026-12-27: [Check my limit](25-borrowing-limit.md) uses the same rules, for the smallest loan.
- 2026-12-24: Loans repaid here count, and what is paid back no longer counts as owed (step 11).
- 2026-12-23 (step 6): Borrow requests use the decisions. Other open requests count too.
- 2026-12-23: Built in step 5.
