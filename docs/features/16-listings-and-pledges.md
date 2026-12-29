# Listings and pledges

**Status:** Done. What happens when a loan is full is in [Agreement and signing](17-agreement-and-signing.md)
**Last updated:** 2026-12-29
**Used by:** Lender, Borrower. Reviewer and Admin can look
**Where:** Mobile app, "Find loans" and "My pledges" on the [home screen](26-app-home.md) of a lender. Staff: on the page of a request

## What it does

An approved borrow request becomes a **listing**: a loan that lenders can see. A lender chooses a loan and makes a **pledge**: a promise to lend part of it. No money moves. When lenders have promised the whole amount, the loan is ready for signing. If that does not happen in 7 days, everyone is free again.

## How to use it

**Lender**
1. Make a [lend request](13-borrow-and-lend-requests.md) first. It must be open before you can pledge.
2. Tap "Find loans". Use "Filter" for the grade, amount or length. Or open your lend request under "My requests" and tap "Loans that fit".
3. Tap a loan. You see what it is for, its cost, and why it has its grade.
4. Type an amount, read the warning, and tick "I understand that I can lose all of this money." Tap "Pledge", then "Pledge" again.
5. "My pledges" shows all your pledges. Tap one to cancel it. That works until the loan is full.

**Borrower:** open the request under "My requests". A bar shows how much is promised, and "Open until" shows the last day.

**Staff:** the page of a borrow request lists its pledges with the lenders. The page of a lend request lists the pledges made from it.

## The rules

**What lenders see:** first name, purpose, amount, length, interest, payments, grade, and seven parts of the score as "Strong", "Fair", "Weak" or "Nothing known". They never see the last name, phone, address, ID, income, points or credit score. The borrower reads this before sending a request. A purpose with a phone or ID number in it is refused.

**Who can pledge how much** (always checked on the server)
- At most NPR 25,000 to one borrower, all their loans together ("Most one lender can lend to one borrower").
- At least NPR 1,000 ("Smallest pledge").
- Not more than the lend request has left, and not more than the loan still needs.
- A pledge leaves nothing open, or at least the smallest pledge. Otherwise nobody could take the rest.
- The loan must fit the grade and length of an open lend request.
- One pledge for each loan. To change the amount, cancel it and pledge again.
- Nobody can lend to themselves.
- Nothing is ever pledged automatically. "Loans that fit" is only a suggestion.

**The lend request:** each pledge uses up part of it. When all is used, it says "Fully pledged". Pledges count towards the total limit of NPR 1,000,000 also after the lend request is used up or cancelled. Cancelling a lend request does not cancel its pledges.

**The end of a listing:** after 7 days ("Days a loan stays listed"), or when the borrower cancels. All pledges end and the amounts go back. A used-up lend request opens again, unless its own time is over.

**Hidden loans:** a loan disappears from "Find loans" when the borrower is deactivated, or when its interest is above the highest rate allowed today.

## What happens behind the scenes

The listing is made in the same moment as the approval. When two lenders want the last part at the same time, the server handles them one after the other: the first gets it, the second reads that others were quicker. Pressing "Pledge" twice makes one pledge.

Every pledge and its end is in the audit log. A pledge cannot be deleted, and its amount cannot be changed, not even in the database. Mifos is not told anything yet, because there is no loan and no money.

The borrower and the lenders get a [message](15-messages.md) when a loan is full. They also get one when it does not happen. If the borrower cancels, only the lenders do.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Listings, pledges, limits, messages | Real |
| The credit data behind the grade | Mock |
| Payments and interest shown | Mifos: real with `MIFOS_MODE=live`, otherwise mock |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "Make a lend request first." | There is no open lend request | Make one, or wait until staff open it |
| "Between NPR 1,000 and NPR ..." in red | The amount is outside the limits | Type another amount. The line under it says what sets the limit |
| "Other lenders were quicker..." | Someone took the last part | Choose another loan |
| "This loan has a lower grade or a longer time than your lend request accepts." | The loan does not fit | Make a second lend request that accepts it |
| "You already have a pledge for this loan." | One pledge for each loan | Cancel it first under "My pledges" |
| "Leave out phone and ID numbers." (borrower) | The purpose has a long number in it | Write only what the loan is for |

## Try it with a demo person

The password of all demo people is `demo-himal-2083`.

1. Sign in as Sita (`9790000101`) and ask to borrow 200,000 for 12 months.
2. Sign in as Prakash (`9790000201`). Open "Find loans" and Sita's loan: the app asks for a lend request first.
3. Make one: 100,000, "B or better", 24 months.
4. Try to pledge 25,001: refused. Pledge 25,000: "Promised".
5. Seven more lenders are needed. "Let the other lenders act" on the [Demo tools](11-demo-tools.md) page does it for seven of them: Hari to Binod. Then Sita sees "Ready to sign". Go on with [Agreement and signing](17-agreement-and-signing.md).

To see a loan expire, stop before the eighth lender. Click "Next day" on the [Demo tools](11-demo-tools.md) page eight times.

## For developers

- Code: `backend/market/` (`services.py`), `mobile/lib/features/market/`
- API: `/api/listings/`, `/api/listings/<id>/pledges/`, `/api/pledges/`, `/api/lend-requests/<id>/matches/`, see `/api/docs/`
- A listing has no status of its own: the borrow request has it. `market/signals.py` follows every move of a borrow request
- Locks are always taken in this order: lender, borrow request, lend request
- `los.services.close_expired` ends listings too. It runs when requests, loans or pledges are read, and when the demo clock moves
- When the borrower is paid, a pledge becomes `LENT`. It still uses up its lend request, and `los.services.lent_by` counts it
- Tests: `backend/market/tests/test_market.py`, `mobile/test/features/market/market_test.dart`
- Settings used: `listing_days`, `lender_cap_per_borrower`, `lender_cap_total`, `min_pledge`, `max_rate_pct`

## Changes

- 2026-12-29: The [new home screen](26-app-home.md) moved this.
- 2026-12-24: Lent money counts towards the limits (step 10).
- 2026-12-24: A full loan can be signed (step 9).
- 2026-12-24: Built in step 8.
