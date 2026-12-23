# Platform settings, scenario and Demo label

**Status:** Done
**Last updated:** 2026-12-23
**Used by:** Admin
**Where:** Staff web portal, "Settings" in the menu

## What it does

Every limit of the platform is on one page, such as the smallest loan or the most one lender can lend to one borrower. An Admin can change them without a programmer. The page also switches between two scenarios: today's 10% legal limit, and a "what if" with higher rates.

## How to use it

**Change a limit**
1. Open "Settings", type the new value, and click "Save settings".
2. A green message says how many settings changed. The app gets the new value at once.

**Switch the scenario**
1. At the top, choose the scenario and click "Switch scenario".
2. While "cap lifted" is on, the line at the top of every page and screen says so.

## The rules

- Start values come from `seed/platform_settings.json`. They are loaded once. Later loads add only what is missing and never undo a change. Only "Reset demo" on the [Demo tools](11-demo-tools.md) page puts all of them back.
- Money and percentages have at most 2 decimals.
- Linked values must make sense: for example, the smallest loan cannot be above the largest.
- In the legal scenario the interest rate can never be above 10% a year.
- Money may never stay in escrow for more than 1 day, and there can never be more than 25 decision rules. Even an Admin cannot go above these.
- Every page and screen shows "Demo".

## What happens behind the scenes

The values are saved in the database, and each change is written in the audit log with the old and new value. If one value is wrong, nothing is saved. The app can read the limits that users need. It cannot read how decisions are scored. The shortest and longest loan, the smallest loan and the highest rate are also sent to [Mifos](08-mifos.md). Most other limits have no effect yet, because the parts that use them (requests, pledges, decisions) are built in later steps.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Settings page | Real |
| The values | Demo suggestions, except the 10% legal limit |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "Must be at most 1." (or another number) | The value is outside what is allowed | Use a smaller value |
| "... cannot be more than ..." | Two limits do not fit together | Correct one of them |
| The app still shows the old scenario | It asks when it opens or comes back to the front | Leave the app and open it again |

## Try it with a demo person

No demo person is needed. Change "Most one lender can lend to one borrower" to 30000, then open `/api/settings/`: it shows 30000.00. Open "Audit log" to see who changed it.

## For developers

- Code: `backend/core/setting_fields.py`, `backend/core/services.py`, `backend/portal/forms.py`, `mobile/lib/core/platform/`, `mobile/lib/core/widgets/demo_strip.dart`
- To read a limit in code: `core.services.platform_settings()["min_pledge"]`
- Tests: `backend/core/tests/test_settings.py`, `mobile/test/core/demo_strip_test.dart`

## Changes

- 2026-12-23: "Reset demo" restores the start values (step 4).
- 2026-12-23: Loan limits and the highest rate are sent to Mifos (step 2).
- 2026-12-23: Built in step 1.
