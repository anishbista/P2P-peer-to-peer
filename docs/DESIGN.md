# P2P Design system: "Danphe" and "Blue"

> The theme is shared by the Django templates and the Flutter app: colours, fonts, icons, badges, the diamond and the weave.
> The layout is not: the app is made for a phone, the staff portal for a computer.
> Claude reads this before any UI work. A change of the theme is made on both sides in the same task.

## Two looks
Everyone chooses for themselves: in the app under Profile, in the portal with the palette button in the top bar. Danphe is the start. A new page must work in both.

| | Danphe | Blue |
|---|---|---|
| Idea | Our own, see below | banknbox, the owner's company |
| Mark | Two linked diamonds | The mark of banknbox, always in its own colours |
| Dark surfaces | The Dhaka weave | Three soft bands of light |
| Icon badge | Rounded diamond | Rounded square, 14. Large: circles |
| Section title | Copper diamond in front | No sign in front |
| Steps | Diamonds | Dots |
| Band | One row of diamonds | A plain line, 4 high |
| Account card | Copper, night text | Night to card-high, white text |
| Fonts | Martel and Mukta | Figtree; Nepali in Mukta, because Figtree has no Devanagari |

The same in both: spacing, radius, sizes, status colours, motion, layout. The agreement PDF is always Danphe: it is a signed document.
Where: app `core/theme/look.dart` (`context.look`), portal `css/tokens.css` and `css/look-blue.css`. A test compares them.

## Idea of Danphe
Colours come from the danphe (Himalayan monal, Nepal's national bird): peacock teal, night green, copper. The pattern comes from Dhaka cloth: stepped diamonds. The result should feel woven, calm and official, never like a generic template.

Rules of thumb:
- **App:** dark woven field at the top, light sheet rising over it. Every screen has this shape, except Home and Profile (there the field is a card on a light page), the pages to get in, and the face scan.
- **Staff portal:** dark woven sidebar on the left, white bar on top, light page. See "Staff portal" below.
- Copper is the thread that marks progress and brand. It is never a button or a status.
- The diamond is the one decorative shape: badges, progress, bullets, logo. No other ornaments.
- One primary (teal) button per screen. On a woven card the main button is white.

## Colours
| Token | Danphe | Blue | Use |
|-------|--------|------|-----|
| primary | #0B5D57 | #1D1D53 | main actions, links, selected |
| primary-dark | #084641 | #121135 | pressed and hovered primary |
| primary-soft | #DCEEEA | #E2E9F7 | icon badges, selected and empty areas |
| link | #0B5D57 | #2B65A0 | icons, links and bars on light surfaces |
| night | #062F33 | #161841 | the woven field (gradient night to night-high) |
| night-high | #0C4A4A | #22306B | lighter end of the field |
| card-high | #0B5D57 | #2E4482 | lighter end of a dark card (app) |
| copper | #E9A06B | #64BEE0 | thread, progress, brand, on night only |
| copper-deep | #A9562A | #2B65A0 | copper on light surfaces |
| surface | #FFFFFF | the same | cards, fields |
| background | #F1F5F4 | #F5F6FB | the sheet |
| border | #D3DFDC | #DDE1ED | card and divider lines |
| border-strong | #8BA39F | #858EAA | field outline |
| text | #0E2426 | #14153A | body text |
| muted | #536967 | #565D78 | secondary text |
| muted-soft | #E3EAE8 | #E6E8F1 | badge of something that is over or not started |
| success / success-soft | #1B7443 / #DDF2E5 | the same | completed |
| warning / warning-soft | #8A5208 / #FBEFD3 | the same | pending |
| danger / danger-soft | #B4232F / #FBE5E5 | the same | failed, destructive |
| chart-1 | #00806A | #2B65A0 | charts in the portal: money lent, and counts |
| chart-2 | #D27C40 | #3A9CC4 | charts in the portal: money that came back |
| late-1 / late-2 / late-3 | #E2A92E / #C85F14 / #96182A | the same | charts in the portal: a little, longer and very late. On time is success |

The chart colours are a little brighter than the brand colours, so that people who see colours differently can tell them apart. Web only: the app has no such charts.

## Spacing
4, 8, 12, 16, 24, 32 (px / logical px). Use only these.

## Radius
App: field and button 26 (one line looks like a pill), notice 16, card 24, sheet 28 (top corners only; also the bar at the bottom). Staff portal: button 26, field 12, card 16, because it shows more on one screen.

## Typography
This is Danphe. In Blue, Figtree takes the place of both, with the same sizes. All fonts are open licence (OFL). Martel and Mukta contain Latin and Devanagari, so English and Nepali look alike.
| Token | Font | Size | Weight | Line height |
|-------|------|------|--------|-------------|
| display (brand name) | Mukta | 40 | 700 | 1.3 |
| h1 | Martel | 26 | 700 | 1.4 |
| h2 | Martel | 18 | 700 | 1.4 |
| body | Mukta | 16 | 400 | 1.5 |
| label / button | Mukta | 16 | 600 | 1.5 |
| caption | Mukta | 14 | 400 | 1.5 |
| name in the bottom bar (app) | Mukta | 12 | 600 | 1.5 |

The brand name, amounts, phone numbers and counts use Mukta: Martel's digits drop below the line.

## The weave
A 14 × 14 cell tile, 3 px per cell. For a cell, `d = |x - 7| + |y - 7|`:
- `d` is 0 or 2: copper, a small diamond with a hole pattern
- `d` is 5 or 6: white thread, the stepped diamond around it
- `d >= 12`: white thread, the small diamond where four tiles meet

White thread at 8% opacity, copper at 40%. The pattern fades in from the left so text stays readable. Web: `backend/static/img/weave.svg`. Mobile: `mobile/lib/core/widgets/weave.dart`.

**Band** (`band.svg`, `WeaveBand`): one row of copper diamonds between two lines, 12 × 9 cells of 2 px. Used once per page at most: welcome and login pages, the account card.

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

Daily check (staff only): All good = success, Could not compare everything = warning, Problem found = danger. Complaints: Waiting for an answer = warning, Answered = success, Too late (staff only) = danger. The dashboard shows each number on a card of its own (`.figures` in `site.css`): what it is in muted, the number at 24, a caption below.

A question from staff is a warning notice. New messages (`Messages` in the app) have a warning badge: "New", and their number on the bell of the home screen. When staff approve less, the reason is a success notice.

Rules pages (staff only, so web only): Approve, Passed, In use and On = success. Staff review, "Failed: ask staff" and Waiting = warning. Decline, "Failed: decline" and Rejected = danger. Skipped, Off and Old = muted.

## Components
- **Demo strip:** the first thing on every page and screen, above the field header. One centred line on night: a small copper diamond, then "Demo" (डेमो) in copper, caption size, weight 600. While the "cap lifted" scenario is on, " · Scenario: cap lifted (not legal today)" follows. It takes its own space and never covers anything. In the staff portal the same label is a pill in the top bar. Web: `includes/demo_label.html`, on every page. Mobile: `DemoStrip` around the whole app in `main.dart`.
- **Field header (app):** woven night field. Holds the brand mark or Back, the language switch, then the page title in white and a short help text.
- **Sheet (app):** background colour, 28 top radius, rises over the field. Holds all content.
- **Step progress:** ten diamonds on a thread. Done = filled copper, current = larger with a white centre, later = outline. Always with "Step x of 10" in words.
- **Icon badge:** upright icon in a rounded diamond, primary on primary-soft; copper outline on the night field. Large version has two outer diamond lines.
- **Button:** primary / secondary / danger. App: at least 52 high. Portal: 44, small ones 38.
- **Bottom bar** (`HomeBar`, app only): floats over the page, surface, radius 28, the only thing with a shadow. The chosen tab is a white filled icon on a primary pill. In the middle a round + button, primary to night.
- **Woven card** (`FieldCard`, app only): the woven field as a card, night to primary, with three soft bands of light. For the main amount and the borrowing limit. Its buttons are white, or white at 12% with a thin border.
- **Fact card** (`FactCard`, app only): small icon and name in muted, the value at 20, a caption. The most important one is primary-soft, with the value at 24 and a round arrow.
- **Parts bar** (`SegmentBar`, app only): one part for each instalment, 6 high, at most 12 parts.
- **Switch** (Borrowing | Lending, app only): a primary pill that slides on muted-soft.
- **Pages to get in** (`EntryScaffold` with `StepForm(isEntry: true)`, app only): mobile number, code, login, new password. Light page, the mark or an icon badge in the middle, h1 and help centred, fields, and the main button at the bottom.
- **Code boxes** (`CodeField`, app only): six circles, 52 or smaller. Filled = primary-soft. The next one has a 2px link border and a soft ring.
- **Face scan** (`FaceScanView`, app only): black in both looks, so the screen does not colour the face. Green line #3DBE78, because success is too dark on black.
- **Card:** surface, 1px border, no shadow. A card that opens something (`TapCard`) shrinks to 97% while it is pressed.
- **Field:** surface fill, 1px border-strong, in the app with a muted leading icon. 2px primary when focused.
- **Section title:** small copper-deep diamond, then h2.
- **Notice:** soft background, icon and text in the status colour. Used for errors, reassurance and reasons.
- **Part bar** (`PartBar`, app only): how much of an amount is there already. Primary on muted-soft, 8 high, with the amount in words below it.
- **Money lines** (`MoneyLines`, app only): payments one below the other in one card. What and when on the left, the amount and a status badge on the right.
- **Status badge:** pill with soft background, dot and label in the status colour.
- **Account card:** copper, night text, weave and band. Approved users only.
- **Icons:** Material Icons on both. The web copies live in `backend/static/fonts/` (made by `backend/static/fonts/build.sh`).
- **Date:** in both calendars, the user's own first: "23 Dec 2026 (8 Poush 2083 BS)", in Nepali "८ पौष २०८३ (२३ डिसेम्बर २०२६)". Mobile: `bothDates`.
- **Amount:** always with currency code, 2 decimals, right-aligned in lists.
- **Motion (app):** the sheet's content rises 24 px into place, 350 ms, once per page. The sheet itself stays still and nothing fades, or the field shows through it. None when the system asks for reduced motion. On Home there is no field behind the content, so there the cards may also fade in, one after the other (60 ms apart). Amounts count up and bars fill in 900 ms, the light on a woven card slides in once in 1200 ms.

## Staff portal
The frame is `backend/templates/base.html`, the styles are in `backend/static/css/site.css`, and the pages in the sidebar in `backend/portal/navigation.py`.

- **Sidebar:** 248 wide, night to night-high, the weave fades in at the bottom. Brand mark on top, then the pages in groups: Dashboard, Daily work, Money, Control, Demo. The page you are on has a lighter background and a copper line on its left. A copper number shows what waits for this person. Everyone sees only their own pages.
- **Top bar:** white, 64 high, stays when the page scrolls. From left to right: search, the Demo label, the platform date, the person with their role, and "Log out". The key `/` jumps to the search. The palette button changes the look.
- **Page:** at most 1280 wide on the background colour. Back link, title in Martel, a short help text in muted, and on the right one button or the status. Then the content.
- **Tabs with a number:** white cards in one row. The chosen one has a primary border and label.
- **Table:** in a card without padding, with a light head row. The whole row opens the item.
- **Charts:** in a card, with an h3 and a caption that says what is counted. Bars at most 24 wide with a 4 radius on top, lines 2, points 8 with a white ring, thin solid lines behind. One scale per chart, never two. The words are in text or muted, never in the colour of a mark. Two kinds of marks need a legend. Each mark shows its exact numbers when you point at it or reach it with Tab, and the same numbers are in a table. A chosen month or stage is primary-soft. Colours keep their meaning when the time changes.
- **Choice of time:** pills in one frame, above the charts they change. The chosen one is primary.
- **Below 960 wide:** the sidebar hides behind a menu button. Below 640 the name of the person hides too.
- **Motion:** the content rises 8 px in 250 ms, and the sidebar slides in. None when the system asks for reduced motion.
- **Login and welcome page:** the dark woven field, as in the app.
- **"All records" (Django admin):** its own layout with our colours and fonts.
