# New home screen of the app: design

**Date:** 2026-12-29. **Approved by the user:** option A, "for now; B may follow".

## Why
The home screen was a list of links. Someone who opens the demo should be impressed at once, and see their own money first. The user gave photos of another loan app as the example.

## Goals
- Home shows what matters now: what is left to pay (or what was lent), the next payment, progress, open requests, the limit.
- It feels alive: amounts count up, bars fill, cards react to a touch, pull down to refresh.
- Borrower, lender, both, and new users each get a home that fits.
- Every page that could be reached before can still be reached.

## Not in this step
Sign-in, the code page and the face check (second step). Dark mode. New kinds of loans.

## Must not happen
- Nothing from the photos that is not true here: no auto-pay, no "pre-approved", no "100% secure". The limit stays "an estimate, not a promise".
- Lenders keep the note that money can be lost. A late borrower never sees red.
- No interest or instalment is worked out in the app. It only adds up amounts from the server, in paisa.

## Approaches
- **A (chosen):** layout and shapes of the photos, our own colours, fonts, weave and diamond.
- **B (perhaps later):** also their navy and blue colours and font. It means changing the portal, the PDF and the logo colours, and it looks like another brand. Colours stay in the token files only, so B is a change of tokens.

## Design
- **Bottom bar**, floating: Home, Loans, +, Requests, Profile. "+" offers Borrow, Lend, Find loans. With one choice it opens at once. Someone without a role has Home and Profile only.
- **Home, top:** letter of the name, today's date, greeting, help (complaints), bell with a dot for new messages.
- **Borrowing | Lending:** a switch, only for people who do both. It also decides what "Loans" shows.
- **Main card:** woven night field. Borrower: left to pay, percent paid back, Pay now, Borrow. Lender: lent, received so far, Find loans, Lend. New: "Start your first loan". An eye hides all amounts on the home screen, and the phone remembers it.
- **Below it:** open request with its status, next payment with "due in 11 days", number of loans, last payment, the loans with one part per instalment, the limit.
- **Profile:** account card, details, bank account, fingerprint, password, language, help and facts, log out.
- **Date:** the demo has its own clock, so `/api/settings/` also gives `today`.
- **Shape:** buttons and fields are pills, cards are rounder. The portal gets pill buttons and slightly rounder cards.
- No movement when the phone asks for reduced motion.
