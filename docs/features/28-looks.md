# Two looks: Danphe and Blue

**Status:** Done
**Last updated:** 2026-12-29
**Used by:** Everyone
**Where:** Mobile app, "Profile", "Look". Staff web portal, the palette button at the top

## What it does

Each person chooses how the app and the portal look. **Danphe** is green and copper with the Dhaka pattern. **Blue** has the colours, the mark and the clean style of banknbox. Nothing else changes: the pages, buttons and words are the same.

## How to use it

**In the app:** tap "Profile", scroll to "Look", and tap "Danphe" or "Blue".

**In the portal:** click the palette at the top, beside "Log out". Click it again to go back.

## The rules

- Danphe is the start for everyone.
- The choice belongs to the phone or to the browser, not to the account. On another phone you choose again.
- The colours of a status (green, orange, red) are the same in both.
- Nepali text uses the same letters in both looks.
- The agreement (PDF) always looks the same, because people sign it.

## What happens behind the scenes

The app saves the choice on the phone. The portal saves it in a cookie, a small note in the browser, for one year. Nothing is sent to anyone.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Both looks | Real |
| The mark of banknbox | Drawn again from a picture. Replace it when the original file is there |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| Danphe again after a while | The app was installed again, or the cookies were deleted | Choose Blue again |
| Old colours in the portal | The browser kept an old file | Load the page again with Ctrl + F5 |

## Try it with a demo person

Log in to the app as Sita (`9790000101`), tap "Profile", then "Blue". Go to "Home".

## For developers

- Code: `mobile/lib/core/theme/look.dart`, `backend/core/looks.py`, `backend/static/css/look-blue.css`, `backend/templates/includes/look_button.html`
- Never write a colour in a page: use `context.look` or a CSS token
- Tests: `mobile/test/core/look_test.dart` (contrast, choice, small phone), `backend/portal/tests/test_look.py` (the app and the portal have the same colours)
- Settings used: none

## Changes

- 2026-12-29: Built.
