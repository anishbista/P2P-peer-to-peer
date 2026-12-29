# Onboarding (KYC registration)

**Status:** Done
**Last updated:** 2026-12-29
**Used by:** New users (Borrower and Lender — before those roles are assigned)
**Where:** Mobile app only. No web screens for users.

## What it does

A new user opens the app, enters their mobile number, and fills in personal and financial details step by step. At the end they submit for review by a staff member. This confirms who the user is before they can borrow or lend money.

## How to use it

1. Open the app and choose your language (English or Nepali). You can change it at any step.
2. Enter your Nepali mobile number and tick the Terms and Conditions box, then tap Continue. "Keep these ready" says what you need later.
3. Enter the 6-digit code sent to your phone, one digit in each round box. "Edit" goes back to the number. (In this demo it is always `123456`.)
4. Fill in your personal details: name, date of birth, gender, address.
5. Take a photo of the front of your National ID card, or choose one from the gallery.
6. Check the details read from the card and correct anything wrong. Tick the box to agree that they are compared with the National ID register, then confirm.
7. Tap "Start scan". A dark page opens with the front camera. Do what the small face shows: look, blink, turn your head, hold still. Then the photo is taken by itself. The cross stops the scan.
8. Enter your work and income information. Salaried workers also need their organisation, job title, and PAN.
9. Take a photo of last year's TDS certificate and check the extracted figures, or tap "Skip for now" if you do not have one.
10. Review all your steps, tick the box to confirm the information is correct, then tap Submit.
11. Choose whether to turn on fingerprint unlock. You can skip this.
12. The app shows "Application submitted". A staff member will check your application.

After submitting, you will not be able to edit your details unless a staff member rejects the application. If rejected, you will see the reason, and you can correct and resubmit.

## The rules

- Mobile number must be a valid Nepali number starting with 97 or 98 (10 digits).
- You must be at least 18 years old.
- The OTP code expires after 5 minutes. You can request a new one after 60 seconds. Five wrong guesses lock the code — request a new one.
- Photos must be JPEG or PNG and no larger than 5 MB.
- PAN is exactly 9 digits.
- Monthly income and other income cannot be negative. TDS cannot exceed gross income.
- Steps must be completed in order. You can close the app and come back — your progress is saved.
- The name, birth date and ID number must match the National ID register, and no other account may use the same ID. See [Outside services and consent](10-outside-services.md).
- Uploading a new NID photo requires you to confirm the data again and redo the face scan.

## What happens behind the scenes

When you enter your phone number, the system creates an OTP record and (in the demo) records the code without sending an SMS. When you verify the code, the system creates a user account and an application record tied to it. Each step you complete saves a record in the database (personal details, NID document, face check, income, TDS certificate). When you submit, the application status changes from `in_progress` to `submitted` and a staff member can then review it.

## Real or mock

| Part | Real or mock |
| --- | --- |
| SMS delivery | Mock — code is always `123456`; nothing is sent |
| NID text reading (OCR) | Mock — echoes your personal details, with an ID number of your own |
| National ID register | Mock — everyone matches, except the demo person Kiran |
| Face and liveness check | Mock — always passes. The movements are not checked: a tick only means that the time for it is over |
| TDS text reading (OCR) | Mock — calculates figures from your income step |
| Data storage | Real — saved in the database |

Mocks only work while `DEMO_SERVICES` is on. When it is not set, it follows debug mode (`DJANGO_DEBUG`).

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "Enter a 10-digit number starting with 97 or 98." | Number does not start with 97 or 98 or is not 10 digits | Check and re-enter |
| "Wait a minute before requesting another code." | A code was just sent | Wait 60 seconds |
| "Too many wrong attempts. Request a new code." | 5 wrong OTP guesses | Tap "Send a new code" |
| "This code has expired. Request a new one." | More than 5 minutes passed | Tap "Send a new code" |
| "You must be at least 18 years old." | Date of birth gives age under 18 | Cannot continue |
| "The photo must be 5 MB or smaller." | Photo file too large | Take a lower-resolution photo |
| "We could not verify your face. Try again." | Liveness check failed | Follow on-screen prompts and retake the selfie |
| "The name or birth date does not match the National ID register..." | The details differ from the register | Correct them to be the same as on the card |
| "This service does not answer right now. Try again later." | A service gave no reply, or debug mode is off | Try again later |

## Try it with a demo person

To see someone stopped at the ID check, use Kiran: see [Outside services and consent](10-outside-services.md). To sign up as a new person:

1. Run `uv run python manage.py runserver`.
2. Run the app on the phone.
3. Enter any valid Nepali number (e.g. `9812345678`) and tick the terms.
4. Enter OTP `123456`.
5. Fill in each step with any values (you must be 18+).
6. Submit.
7. Open the portal at `http://localhost:8000/portal/` as a staff user and approve or reject.

## For developers

- Code (backend): [backend/registration/](../../backend/registration/) — `models.py`, `services.py`, `providers.py`, `exceptions.py`, `api/`
- Code (mobile): [mobile/lib/features/registration/](../../mobile/lib/features/registration/)
- Tests (backend): [backend/registration/tests/](../../backend/registration/tests/)
- Tests (mobile): [mobile/test/features/registration/](../../mobile/test/features/registration/)
- Settings used: `REGISTRATION_USE_MOCKS` (follows `DEMO_SERVICES`), `TERMS_VERSION`
- Dev OTP: `123456`

## Changes

- 2026-12-29: New look of the first two steps, round boxes for the code, and a dark page with a small moving face for the scan.
- 2026-12-23 (step 4): Added the National ID check with consent.
- 2026-12-23 (step 1): Photo uploads, code requests and submitting are safe to repeat if the connection drops. Corrected button names and messages on this page.
- 2026-12-23: Feature documented in step 0.
