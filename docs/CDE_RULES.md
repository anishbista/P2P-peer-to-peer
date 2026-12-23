# CDE: the credit decision engine

The CDE answers one question for the LOS: is this borrower acceptable for this loan? It checks 25 rules and gives a result, a grade and the reasons. All its data is mock for now.

The rules live in `seed/cde_rules.json`. That file is the source. This page explains it.

## How a decision is made

```mermaid
flowchart TB
  A["LOS sends a borrow request"] --> B["Collect facts<br/>user, bureau, income, bank, platform"]
  B --> C[Run all 25 rules]
  C --> D{Any STOP rule failed?}
  D -->|yes| X[Decline, with reasons]
  D -->|no| E{Any REVIEW rule failed?}
  E -->|yes| Y[Send to staff]
  E -->|no| F{How many points?}
  F -->|70 or more| Z["Approve<br/>grade, rate, limit"]
  F -->|50 to 69| Y
  F -->|under 50| X
```

Always run every rule, even after one fails, so the person sees all the reasons at once.

## STOP rules (11): any failure means no

| Code | Rule | Passes when | If data is missing |
| --- | --- | --- | --- |
| R01 | Identity approved | `user.kyc_status` is APPROVED | Decline |
| R02 | Age allowed | `user.age_years` between 18 and 65 | Decline |
| R03 | Not blacklisted | `bureau.is_blacklisted` is no | Staff review |
| R04 | Credit score high enough | `bureau.score` at least `min_bureau_score` | Skip the rule |
| R05 | No seriously late loan | `bureau.days_late_now` at most 90 | Skip the rule |
| R06 | Within the borrowing limit | `application.p2p_total_after` at most `application.borrower_cap` | Decline |
| R07 | Loan length allowed | `application.term_months` between `min_term_months` and `max_term_months` | Decline |
| R08 | Interest within the cap | `application.rate_pct` at most `max_rate_pct` | Decline |
| R09 | Can afford the instalment | `application.burden_pct` at most `max_burden_pct` | Decline |
| R10 | Minimum income | `income.monthly` at least `min_monthly_income` | Decline |
| R11 | Up to date on this platform | `platform.days_late_now` is 0 | Skip the rule |

R08 can only fail if someone sets a wrong rate. It is there as a safety net.

## REVIEW rules (7): any failure sends it to a person

| Code | Rule | Passes when | If data is missing |
| --- | --- | --- | --- |
| R12 | Enough credit history | `bureau.months_history` at least 3 | Staff review |
| R13 | Comfortable instalment | `application.burden_pct` at most `review_burden_pct` | Staff review |
| R14 | Not applying everywhere | `bureau.inquiries_90d` at most 5 | Skip the rule |
| R15 | Not too many loans | `bureau.active_loans` at most 4 | Skip the rule |
| R16 | Income confirmed | `income.is_verified` is yes | Staff review |
| R17 | Bank account name matches | `bank.name_match_pct` at least 90 | Staff review |
| R18 | Phone not shared | `device.other_accounts` is 0 | Skip the rule |

## POINTS rules (7): up to 100 points

| Code | What earns points | Most | How |
| --- | --- | --- | --- |
| R19 | Credit score (`bureau.score`) | 40 | Rises evenly from 60 (0 points) to 960 (40 points) |
| R20 | Room in monthly budget (`application.burden_pct`) | 20 | at most 30: 20, at most 40: 10, otherwise 0 |
| R21 | Steady work or business (`income.months_in_work`) | 10 | at least 24: 10, at least 12: 6, at least 6: 3, otherwise 0 |
| R22 | Pays on time (`bureau.on_time_pct_12m`) | 10 | at least 98: 10, at least 90: 6, at least 80: 3, otherwise 0 |
| R23 | Cushion in the bank (`bank.balance_to_instalment`) | 10 | at least 2: 10, at least 1: 5, otherwise 0 |
| R24 | Saves regularly (`bank.positive_months_6m`) | 5 | at least 6: 5, at least 4: 3, otherwise 0 |
| R25 | Good record here (`platform.loans_repaid`) | 5 | at least 2: 5, at least 1: 3, otherwise 0 |

The first matching line wins. Round to a whole point.

| Grade | Points | Meaning |
| --- | --- | --- |
| A | 85 to 100 | Very strong |
| B | 70 to 84 | Good |
| C | 50 to 69 | Staff must look |
| D | Under 50 | Not accepted |
| NEW | No credit score | Not graded, and never approved automatically. Staff decide, up to the starter limit |

## Numbers worked out before the rules run

- **`application.rate_pct`**: the highest rate allowed in the active scenario. The final rate depends on the grade and can only be the same or lower.
- **Instalment**: from the Mifos preview, at that highest rate.
- **`application.burden_pct`**: (instalments elsewhere + this instalment) ÷ monthly income × 100.
- **`application.p2p_total_after`**: this loan + what the person already owes on the platform.
- **`application.borrower_cap`**: Rs 500,000 with a salary or business account, otherwise Rs 200,000.
- **`bank.balance_to_instalment`**: average bank balance ÷ this instalment.

The last one and `application.burden_pct` are rounded to 2 decimals before they are compared. Bikash's 0.997 with the cap lifted counts as 1.

**If a service does not answer, no decision is made.** "If data is missing" is for a service that answers but does not know.

## The approved limit

Shown to the borrower as "You can borrow up to ...". It is the smaller of:

1. The borrower cap minus what they already owe here.
2. The loan whose instalment brings the burden to exactly 40% of income, for the same number of months.

Round down to the nearest Rs 1,000, but never below the loan that was just approved. Sita's limit is Rs 295,000.

## The two scenarios

| | 10% legal cap (default) | Cap lifted (not legal today) |
| --- | --- | --- |
| Highest rate | 10% | 15% |
| Lowest credit score | 721 | 541 |
| Rate by grade | 10% for all | A 10%, B 13%, C and NEW 15% |

Show "Scenario: cap lifted" on every screen while the second one is on.

## Correct answers for the demo people

These come from running the rules. Use them as automated tests. The full detail is under `expected` in `seed/demo_people.json`.

| Person | Asks for | At the 10% cap | If the cap is lifted |
| --- | --- | --- | --- |
| Sita Demo | Rs 200,000, 12 months | Approved, 87 points, grade A, 10% interest | Approved, 87 points, grade A, 10% interest |
| Ramesh Demo | Rs 150,000, 12 months | Declined: R04 | Approved, 72 points, grade B, 13% interest |
| Anita Demo | Rs 50,000, 12 months | Staff review: R12 | Staff review: R12 |
| Bikash Demo | Rs 100,000, 12 months | Declined: R03, R04 | Declined: R03, R04 |
| Kiran Demo | Rs 80,000, 12 months | Declined: R01 | Declined: R01 |
| Maya Demo | Rs 100,000, 12 months | Approved, 86 points, grade A, 10% interest | Approved, 81 points, grade B, 13% interest |
| Nirmala Demo | Rs 400,000, 24 months | Approved, 88 points, grade A, 10% interest | Approved, 88 points, grade A, 10% interest |

The CDE accepts Nirmala. The LOS still sends her to staff, because the amount is above Rs 300,000. See `docs/LOS.md`.

Kiran is normally stopped during sign-up, so he never reaches the CDE. The table shows that R01 would stop him anyway.

## Changing the rules

- At most 25 rules can be active. Switch one off before adding another.
- One staff member asks for the change and another approves it.
- Each change makes a new version. Old decisions keep the version they were made with.
- Try the new version on all demo people before it goes live. The page shows it before you approve.
- Limits that come from the settings are changed on the settings page.

## Never use these

Caste, religion, ethnicity, gender, marital status or home district. Also never use contacts, photos or messages from the phone.
