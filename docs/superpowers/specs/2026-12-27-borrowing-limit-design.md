# Borrowing limit in the app: design

**Why:** a borrower should know where they stand before they apply. Today the form says "up to NPR 500,000" to everyone with a salary, also to Ramesh, whose score is too low for any loan.

## Decided by the user

- Show borrowers their credit score, how much they can borrow (lowest and highest), and what else helps.
- They see it when they tap "Check my limit" and agree to the check. Not by itself after the login.

## Approaches

1. **A check of its own (chosen).** The person agrees, the 25 rules run for the smallest loan, and the card shows the result.
2. Only after the first request. Less work, but no help for someone who has never asked.
3. At every login. Not allowed: a credit check needs the person's consent.

## What it does

- A card on the home screen of borrowers. First "Check my limit"; afterwards the limit, the score, the grade, the monthly payment they can carry, what helps, the date, and "Ask for a loan".
- Three outcomes: **ready** (a limit), **our team checks** (a limit if we can tell, for example the starter limit without credit history), **not now** (no limit, the reasons, and what can help).
- The limit is the same number as "You can borrow up to ..." after an approved request, for 12 months. The words say "estimate": amount and months still change the answer.
- Loans and open requests here are counted each time the card is shown, without asking the bureau again.
- A check is valid for "Days a decision stays valid" (30). After that, or when the scenario changes, the card asks for a new one.
- Only the borrower sees the score. Points and rule results stay with staff. Lenders see what they saw before.

## How

- The check is a normal decision of the CDE (`decide_for`), for the smallest loan, and a `LimitCheck` in `los` that points to it. The formula of the limit stays in one place, `cde/engine.py`.

## Not included

A limit for other lengths than 12 months, a history of the score, a score for lenders.
