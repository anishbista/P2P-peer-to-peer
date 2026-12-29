# Bank balances of the users

**Status:** Done
**Last updated:** 2026-12-29
**Used by:** Admin
**Where:** Staff web portal, "Bank balances" in the menu, group "Demo"

## What it does

Every user has invented money at the mock bank (a stand-in for a real bank). An Admin sees how much, and can change it. So you can show what happens when someone cannot pay.

## How to use it

**One user**
1. Open "Bank balances". Search by name, mobile number or National ID number.
2. Click the person. Type the new balance and click "Save balance".

**Everyone**
1. Click "Set for everyone…".
2. Type the amount, tick the box and click "Save balance".

## The rules

- Only an Admin can open it, and only in the demo (`DEMO_SERVICES` is on).
- The balance is 0 or more, with at most two decimals.
- A payment works only when the balance is at least as large. This is true for instalments, fees and shares of lenders.
- Money that arrives is added, money that is paid is taken off.
- **The credit score does not change.** The credit check uses the average balance from the invented history of the person.
- "Reset demo" gives the demo people their first balance back.

## What happens behind the scenes

The new amount is saved as a new record with the name of the Admin. Older records and payments are never changed. The balance is the newest amount plus and minus the payments after it. The audit log gets one line, also when all balances are set at once.

## Real or mock

| Part | Real or mock |
| --- | --- |
| The page, the rule, the audit log | Real |
| The money and the bank | Mock |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "Ensure this value is greater than or equal to 0." | The amount is below zero | Type 0 or more |
| In the app: "The last payment did not work." | The balance was too small | Set a higher balance, then pay again in the app |
| The page is not in the menu | You are not an Admin, or this is not a demo | Ask an Admin |

## Try it with a demo person

1. Set the balance of Sita (`9790000101`) to `1000`.
2. In the app, let her pay an instalment. It does not work, and she can try again.
3. Set `100000`. Now the payment works, and the page shows what is left.

## For developers

- Code: `set_balance` and `balance_of` in `backend/demo/services.py`, `MockBalance` in `backend/integrations/models.py`, `balance` in `backend/integrations/outside/mocks.py`
- Tests: `backend/portal/tests/test_balances.py`, `backend/demo/tests/test_demo.py`
- Settings used: `DEMO_SERVICES`

## Changes

- 2026-12-29: Built.
