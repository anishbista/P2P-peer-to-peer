# Account login

**Status:** Done
**Last updated:** 2026-12-29
**Used by:** Approved users (Borrower, Lender)
**Where:** Mobile app — login screen, password screen, Profile on the home screen

## What it does

After their KYC application is approved, a user creates a password in the app. From then on they open the app with that password, or with their fingerprint if they set it up during registration. They can change their password, reset it if they forget it, and sign in on a new phone.

## How to use it

**First login after approval:**
1. The app shows "Create a password". The user enters and confirms a new password.
2. The [home screen](26-app-home.md) opens.

**Returning login:**
1. Open the app. The login screen shows the saved phone number.
2. Enter the password, or tap the fingerprint button if fingerprint unlock is on.

**Forgot password:**
1. On the login screen, tap "Forgot password".
2. Tap "Send code". On a phone without a saved account, type the mobile number first. (In the demo the code is always `123456`.)
3. Enter the code, then enter and confirm a new password. The user is signed in.

**New phone:**
1. Open the app, choose a language, and tap "Already approved? Log in with password".
2. Enter the mobile number and password.

"Use another number" on the login screen removes the saved account from that phone.

**Change password:**
1. Tap "Profile", then "Change password".
2. Enter the current password, then the new one twice. All other devices are signed out.

## The rules

- Only an approved, active user can create or use a password.
- Password must be at least 8 characters, not all digits, and not a common word.
- 5 wrong password attempts lock that number for 15 minutes (whether registered or not).
- The same 5-attempt lock applies to the staff portal login.
- Wrong number and wrong password give the same error message so no one can tell if a number is registered.
- Changing or resetting the password deletes the token on other devices, signing them out.
- Fingerprint unlock only works on the phone where it was set up. No fingerprint data is sent to the server.

## What happens behind the scenes

The server stores a DRF token for each user. The mobile app stores that token in secure storage. When the user logs in, the server checks the password, then returns the user's token (a long secret that proves who they are). When the password is changed, the old token is deleted and a new one is returned. The fingerprint on the phone unlocks the app without touching the server — the token is already saved.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Password check | Real |
| Fingerprint unlock | Real (device biometric) |
| OTP for forgot password | Mock (code is `123456`) |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "The mobile number or password is not correct." | Wrong password, unknown number, or staff deactivated the account | Check number and password; use Forgot password if needed |
| "Too many wrong attempts. Try again in 15 minutes." | 5 wrong attempts | Wait, then try again |
| "This password is too easy to guess. ..." | The new password is short, only numbers, or common | Choose another |
| "Staff accounts cannot use the app. Use the web portal." | The number belongs to a staff account | Use the web portal |
| "Your application has not been approved yet." | Application not yet approved | Wait for approval |

## Try it with a demo person

Quickest: log in as Sita with `9790000101` and the password on the [Demo tools](11-demo-tools.md) page. To start from an approval:

1. Register and have a staff member approve the application.
2. The app will show the create-password screen.
3. Create a password, sign out, and sign back in with it.
4. Try a wrong password five times to test the lockout.

## For developers

- Code (backend): [backend/accounts/](../../backend/accounts/) — `services.py`, `api/`
- Code (mobile): [mobile/lib/features/account/](../../mobile/lib/features/account/)
- Tests (backend): [backend/accounts/tests/](../../backend/accounts/tests/)
- Tests (mobile): [mobile/test/features/account/](../../mobile/test/features/account/)
- Settings used: none specific to login

## Changes

- 2026-12-29: Login, forgotten password and the code have the new look of the sign-in.
- 2026-12-29: The [new home screen](26-app-home.md): details, fingerprint, password and "Log out" are under "Profile".
- 2026-12-23 (step 1): Staff accounts are refused in the app. Corrected the messages and the new-phone steps on this page.
- 2026-12-23: Feature documented in step 0.
