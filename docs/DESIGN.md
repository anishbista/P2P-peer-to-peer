# P2P Design system: "Danphe"

> Shared by the Django templates and the Flutter theme so web and mobile match.
> Claude reads this before any UI work. A change here is made on both sides in the same task.

## Idea
Colours come from the danphe (Himalayan monal, Nepal's national bird): peacock teal, night green, copper. The pattern comes from Dhaka cloth: stepped diamonds. The result should feel woven, calm and official, never like a generic template.

Rules of thumb:
- Dark woven field at the top, light sheet rising over it. Every page on both sides has this shape.
- Copper is the thread that marks progress and brand. It is never a button or a status.
- The diamond is the one decorative shape: badges, progress, bullets, logo. No other ornaments.
- One primary (teal) button per screen.

## Colours
| Token | Value | Use |
|-------|-------|-----|
| primary | #0B5D57 | main actions, links, selected |
| primary-dark | #084641 | pressed and hovered primary |
| primary-soft | #DCEEEA | icon badges, selected and empty areas |
| night | #062F33 | the woven field (gradient night to night-high) |
| night-high | #0C4A4A | lighter end of the field |
| copper | #E9A06B | thread, progress, brand, on night only |
| copper-deep | #A9562A | copper on light surfaces |
| surface | #FFFFFF | cards, fields |
| background | #F1F5F4 | the sheet |
| border | #D3DFDC | card and divider lines |
| border-strong | #8BA39F | field outline |
| text | #0E2426 | body text |
| muted | #536967 | secondary text |
| muted-soft | #E3EAE8 | badge of something that is over or not started |
| success / success-soft | #1B7443 / #DDF2E5 | completed |
| warning / warning-soft | #8A5208 / #FBEFD3 | pending |
| danger / danger-soft | #B4232F / #FBE5E5 | failed, destructive |

## Spacing
4, 8, 12, 16, 24, 32 (px / logical px). Use only these.

## Radius
Field and button 14, card 20, sheet 28 (top corners only).

## Typography
Both fonts are open licence (OFL) and contain Latin and Devanagari, so English and Nepali look alike.
| Token | Font | Size | Weight | Line height |
|-------|------|------|--------|-------------|
| display (brand name) | Mukta | 40 | 700 | 1.3 |
| h1 | Martel | 26 | 700 | 1.4 |
| h2 | Martel | 18 | 700 | 1.4 |
| body | Mukta | 16 | 400 | 1.5 |
| label / button | Mukta | 16 | 600 | 1.5 |
| caption | Mukta | 14 | 400 | 1.5 |

The brand name, amounts, phone numbers and counts use Mukta: Martel's digits drop below the line.

## The weave
A 14 × 14 cell tile, 3 px per cell. For a cell, `d = |x - 7| + |y - 7|`:
- `d` is 0 or 2: copper, a small diamond with a hole pattern
- `d` is 5 or 6: white thread, the stepped diamond around it
- `d >= 12`: white thread, the small diamond where four tiles meet

White thread at 8% opacity, copper at 40%. The pattern fades in from the left so text stays readable. Web: `backend/static/img/weave.svg`. Mobile: `mobile/lib/core/widgets/weave.dart`.

**Band** (`band.svg`, `WeaveBand`): one row of copper diamonds between two lines, 12 × 9 cells of 2 px. Used once per page at most: welcome and login pages, the top edge of the web header, the account card.

## Status names and colours
| Status | Label | Colour |
|--------|-------|--------|
| pending | Pending | warning |
| completed | Completed | success |
| failed | Failed | danger |

Applications use the same colours: in progress = muted, submitted (Waiting for review) = warning, approved = success, rejected = danger.

Mifos page (staff only, so web only): Connected = success, Not connected = danger. Changes in the outbox: Waiting = warning, Sent = success, Refused = danger.

Borrow and lend requests. The Nepali words are in `mobile/lib/l10n/app_ne.arb`, the choice of colour in `mobile/lib/features/requests/presentation/labels.dart`. The web uses the same ones.

| Status | Label | Colour |
|--------|-------|--------|
| SUBMITTED | Not finished | muted |
| IN_REVIEW | Being checked | warning |
| NEEDS_INFO | We have a question | warning |
| LISTED | Approved | success |
| SIGNING | Ready to sign | warning |
| FUNDING | Collecting the money | warning |
| PAID_OUT | Paid out | success |
| DECLINED | Declined | danger |
| CANCELLED | Cancelled | muted |
| EXPIRED | Time is over | muted |
| REFUNDED | Not paid out | danger |
| OPEN (lend) | Open | success |
| USED_UP (lend) | Fully pledged | success |

Pledges (`mobile/lib/features/market/presentation/labels.dart`): Promised and Lent = success, Loan is full, Everyone has signed, Send your share and Share sent = warning (app only), Cancelled and Loan did not happen = muted. Parts of the score: Strong = success, Fair = warning, Weak = danger, Nothing known = muted. A grade badge is success; "Does not fit your lend request" is muted.

Loans in the app (`mobile/lib/features/loans/presentation/labels.dart`): Running and Paid back = success, Payment is late = warning. For the borrower, "Very late" (defaulted) and Written off are warning too. For lenders and staff, Defaulted and Written off = danger. A write-off (staff only): Waiting for a second person = warning, Approved = success, Not written off = muted. Instalments: Paid = success, On its way and Late = warning, To pay and Not needed = muted. A borrower never sees red for being late: reminders stay polite.

Transfers (staff only, so web only): Done = success, Waiting for the person and Waiting for the bank = warning, Failed = danger, Not needed = muted. In the app a payment is a notice: to pay or on its way = warning, arrived or paid back = success, failed = danger. Compared balances: Equal = success, on the way to Mifos = warning, Different = danger, Unknown = muted.

Agreements: Signed and Unchanged = success, "Not yet" (web: "Not signed yet") = warning, Changed or missing = danger, Not made yet = muted. The PDF uses the same fonts and colours.

Daily check (staff only): All good = success, Could not compare everything = warning, Problem found = danger. Complaints: Waiting for an answer = warning, Answered = success, Too late (staff only) = danger. The dashboard shows each number on a card of its own (`.figures` in `site.css`): what it is in muted, the number at 26, a caption below.

A question from staff is a warning notice. New messages (`Messages` in the app) have a warning badge: "New", and "1 new" on the home screen. When staff approve less, the reason is a success notice.

Rules pages (staff only, so web only): Approve, Passed, In use and On = success. Staff review, "Failed: ask staff" and Waiting = warning. Decline, "Failed: decline" and Rejected = danger. Skipped, Off and Old = muted.

## Components
- **Demo strip:** the first thing on every page and screen, above the field header. One centred line on night: a small copper diamond, then "Demo" (डेमो) in copper, caption size, weight 600. While the "cap lifted" scenario is on, " · Scenario: cap lifted (not legal today)" follows. It takes its own space and never covers anything. Web: `.demo-strip` in `base.html` and `admin/base_site.html`. Mobile: `DemoStrip` around the whole app in `main.dart`.
- **Field header:** woven night field. Holds the brand mark or Back, the language switch (mobile) or navigation (web), then the page title in white and a short help text.
- **Sheet:** background colour, 28 top radius, rises over the field. Holds all content.
- **Step progress:** ten diamonds on a thread. Done = filled copper, current = larger with a white centre, later = outline. Always with "Step x of 10" in words.
- **Icon badge:** upright icon in a rounded diamond, primary on primary-soft; copper outline on the night field. Large version has two outer diamond lines.
- **Button:** primary / secondary / danger; 14 radius, at least 52 high.
- **Card:** surface, 1px border, no shadow, 20 radius.
- **Field:** surface fill, 1px border-strong, 14 radius, muted leading icon. 2px primary when focused.
- **Section title:** small copper-deep diamond, then h2.
- **Notice:** soft background, icon and text in the status colour. Used for errors, reassurance and reasons.
- **Part bar** (`PartBar`, app only): how much of an amount is there already. Primary on muted-soft, 8 high, with the amount in words below it.
- **Money lines** (`MoneyLines`, app only): payments one below the other in one card. What and when on the left, the amount and a status badge on the right.
- **Status badge:** pill with soft background, dot and label in the status colour.
- **Account card:** copper, night text, weave and band. Approved users only.
- **Icons:** Material Icons on both. The web copies live in `backend/static/fonts/` (made by `backend/static/fonts/build.sh`).
- **Date:** in both calendars, the user's own first: "23 Dec 2026 (8 Poush 2083 BS)", in Nepali "८ पौष २०८३ (२३ डिसेम्बर २०२६)". Mobile: `bothDates`.
- **Amount:** always with currency code, 2 decimals, right-aligned in lists.
- **Motion:** the sheet's content rises 24 px into place, 350 ms, once per page. The sheet itself stays still and nothing fades, or the field shows through it. None when the system asks for reduced motion.
