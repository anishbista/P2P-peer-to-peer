# Account login

**Status:** Done
**Last updated:** 2026-12-23
**Used by:** Approved users (Borrower, Lender)
**Where:** Mobile app — login screen, password screen, account home

## What it does

After their KYC application is approved, a user creates a password in the app. From then on they open the app with that password, or with their fingerprint if they set it up during registration. They can change their password, reset it if they forget it, and sign in on a new phone.

## How to use it

**First login after approval:**
1. The app shows "Create a password". The user enters and confirms a new password.
2. The home screen opens.

**Returning login:**
1. Open the app. The login screen shows the saved phone number.
2. Enter the password, or tap the fingerprint button if fingerprint unlock is on.

**Forgot password:**
1. On the login screen, tap "Forgot password".
2. Enter the mobile number. An OTP is sent (demo: always `123456`).
3. Enter the code, then enter and confirm a new password. The user is signed in.

**New phone:**
1. On the login screen, tap "Use another number" to remove the saved account.
2. Enter the phone number and OTP to sign in, then enter the password.

**Change password:**
1. On the account home screen, tap Change password.
2. Enter the old password and the new one. All other devices are signed out.

## The rules

- Only an approved, active user can create or use a password.
- Password must be at least 8 characters, not all digits, and not a common word.
- 5 wrong password attempts lock that number for 15 minutes (whether registered or not).
- The same 5-attempt lock applies to the staff portal login.
- Wrong number and wrong password give the same error message so no one can tell if a number is registered.
- Changing or resetting the password deletes the token on other devices, signing them out.
- Fingerprint unlock only works on the phone where it was set up. No fingerprint data is sent to the server.

## What happens behind the scenes

The server stores a DRF token for each user. The mobile app stores that token in secure storage. When the user logs in, the server checks the password, then returns a fresh token. When the password is changed, the old token is deleted and a new one is returned. The fingerprint on the phone unlocks the app without touching the server — the token is already saved.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Password check | Real |
| Fingerprint unlock | Real (device biometric) |
| OTP for forgot password | Mock (code is `123456`) |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "Invalid credentials" | Wrong password or unknown number | Check number and password; use Forgot password if needed |
| "Account is locked for 15 minutes" | 5 wrong attempts | Wait, then try again |
| "Account is disabled" | Staff deactivated the account | Contact support |
| "Only approved users can log in with a password" | Application not yet approved | Wait for approval |

## Try it with a demo person

There are no demo people seeded yet (step 4). To try it manually:

1. Register and have a staff member approve the application.
2. The app will show the create-password screen.
3. Create a password, sign out, and sign back in with it.
4. Try a wrong password five times to test the lockout.

## For developers

- Code (backend): [backend/accounts/](backend/accounts/) — `services.py`, `api/`
- Code (mobile): [mobile/lib/features/account/](mobile/lib/features/account/)
- Tests (backend): [backend/accounts/tests/](backend/accounts/tests/) — 17 tests
- Tests (mobile): [mobile/test/features/account/](mobile/test/features/account/) — 4 tests
- Settings used: none specific to login

## Changes

- 2026-12-23: Feature documented in step 0.
