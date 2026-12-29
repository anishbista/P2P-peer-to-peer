# P2P Spec

> Source of truth for registration, login and the admin portal. Claude reads this before changing them.
> Lending is specified elsewhere: `LOS.md` (requests and approvals), `CDE_RULES.md` (decisions), `ARCHITECTURE.md` (design and API), `BUILD_STEPS.md` (order of work).
> Fill each section by asking Claude: "Interview me about <feature>, then write it here."

## Product summary
A peer-to-peer lending prototype for Nepal, modelled on Indian P2P lending platforms. Users register and complete KYC in the mobile app. Lending and borrowing are described in `LOS.md`, and each feature in `features/`.

## Roles
| Role | Can do |
|------|--------|
| User | Register and complete KYC in the mobile app; once approved, log in with a password or fingerprint |
| Staff (Reviewer, Finance, Admin, Auditor) | Use the web portal. A Reviewer handles users and applications. See `features/04-roles-and-access.md` |

## Core entities
_e.g. User, Wallet, Offer, Transaction. List key fields and relationships._

## State machines
_For each entity with a status: states, allowed transitions, who triggers each, side effects._

## Features
<!-- One section per feature, copy this template -->
### Feature: _name_
- **Goal:**
- **Who:**
- **Flow:**
- **Rules / validation:**
- **Edge cases:**
- **Web pages:**
- **Mobile screens:**
- **API endpoints:**

### Feature: Registration (KYC onboarding)
- **Goal:** take a new user from mobile number to a submitted KYC application.
- **Who:** any new user. Mobile app only; no web pages.
- **Language:** Nepali / English is chosen on the first screen, saved on the device, and changeable during the flow.

**Flow**

| # | Step | Collects / does |
|---|------|-----------------|
| 1 | Mobile number | Nepali mobile number. Submit stays disabled until the Terms & Conditions box is ticked. Server stores T&C version and time accepted. |
| 2 | OTP | 6 digits. Always `123456` for now (no SMS gateway). |
| 3 | Personal details | First, middle (optional), last name; date of birth; gender; email (optional); province, district, municipality, ward |
| 4 | Upload NID | Front of the card only, by camera or gallery. Data extraction is mocked. |
| 5 | Confirm NID data | Extracted fields pre-filled and editable; user agrees to the National ID check, confirms and saves. No match, not found or already used: the user stays here |
| 6 | Face scan and liveness | Front-camera selfie after on-screen prompts (look, blink, turn head, hold still) on a full page of its own. Verdict is mocked. |
| 7 | Work and income | Income source; organization, designation, employment type, years of service; monthly income; other income (optional); PAN |
| 8 | Last year's TDS | Certificate photo by camera or gallery. Mock extraction fills fiscal year, employer, PAN, gross income, tax deducted; user confirms. Optional: can be skipped. |
| 9 | Review and approve | Check mark beside each completed step, tap to edit; user declares the data is correct and submits |
| 10 | Fingerprint | Turns on device fingerprint unlock; can be skipped |

**Mocked NID fields:** NID number, full name (English and Nepali), date of birth, gender, citizenship number, permanent address, father's name, mother's name. _Not checked against a real card; confirm before replacing the mock._

**Rules / validation**
- Mobile: 10 digits starting with 97 or 98, stored as `+977XXXXXXXXXX`.
- User must be 18 or older.
- OTP expires after 5 minutes and locks after 5 wrong attempts; a new one can be requested after 60 seconds.
- The fixed OTP and mock extraction work only when the server runs in debug mode.
- PAN is 9 digits. Amounts are NPR decimals, never negative; tax deducted cannot exceed gross income.
- Images: JPEG or PNG, at most 5 MB, never publicly accessible.
- Steps are completed in order. The server decides the current step, so a user can close the app and resume.
- Steps 4 to 9 have a Back button to the step before. Finished photo and face steps can be kept without redoing them. Back on step 3 signs out, after asking, to use another number. There is no going back after submitting.
- TDS is optional for everyone; the user can skip step 8.
- Organization, designation, employment type and PAN are required for salaried users and optional for others.
- Fingerprints never leave the device; the server stores only on/off.

**Edge cases**
- Known number, unfinished registration: resume at the current step after OTP.
- Known number, already submitted: show the application status after OTP.
- Number added by an admin: the user accepts the terms at step 1 and continues with whatever is missing.
- Unreadable image: retake, or type the fields by hand.
- Camera permission denied: explain and offer gallery (not for the face scan).
- No fingerprint hardware or none enrolled: explain and allow skip.
- Editing an earlier step from review keeps the later steps. Uploading a new NID requires confirming the data and repeating the face scan.

**Status:** `in_progress` → `submitted` (user approves at step 9) → `approved` / `rejected` (admin review in the portal). A rejected user sees the reason and can reopen the application (`rejected` → `in_progress`), correct it and submit again.

**API endpoints** (all under `/api/registration/`)
- Public: `POST otp/request/`, `POST otp/verify/` (returns an auth token)
- Token required: `GET /` (status, current step, saved data), `PUT personal/`, `POST nid/`, `PUT nid/confirm/`, `POST face/`, `PUT income/`, `POST tds/`, `PUT tds/confirm/`, `POST tds/skip/`, `POST submit/`, `POST reopen/`, `PUT biometric/`

### Feature: Account login
- **Goal:** an approved user opens the app with a password or fingerprint instead of an SMS code.
- **Who:** users whose application is `approved`. Everyone else keeps signing in with an SMS code to follow their application.
- **Flow:**
  1. After approval the app asks the user to create a password. Nothing else opens until they do.
  2. Home shows their loans. "Profile" shows their verified details, a fingerprint switch, change password and log out.
  3. Opening the app again, or logging out, shows the login screen: password, or fingerprint if it is on.
  4. "Use another number" removes the account from the phone. On a new phone the user logs in with number and password.
  5. "Forgot password" sends an SMS code; code + new password logs the user in.
- **Rules / validation:**
  - Only an approved, active user can create a password or log in with one.
  - Password: at least 8 characters, not only numbers, not a common one (Django validators).
  - 5 wrong passwords lock that number for 15 minutes, whether or not it is registered. The same limit protects admin login.
  - A wrong number and a wrong password give the same answer. "Forgot password" gives the same answer for unknown numbers.
  - Changing or resetting the password signs out the user's other phones.
  - The fingerprint only unlocks the login already saved in that phone's secure storage. No fingerprint data is sent.
- **Mobile screens:** login, forgot password, create / change password, home, profile.
- **API endpoints** (under `/api/auth/`): public `POST login/`, `POST password/forgot/`, `POST password/reset/`; token required `POST password/` (create or change). All but `forgot` return a token and the registration.

### Feature: Admin portal
- **Goal:** staff manage users and decide on KYC applications.
- **Who:** Django staff accounts with a role: see `features/04-roles-and-access.md`. The first one is made with `manage.py createsuperuser`. Web only, English only. Staff accounts are never listed as users.
- **Web pages** (under `/portal/`): login; user list with counts, search (name, number, NID) and status filter; user detail with photos; add user; edit one section; delete with confirmation.
- **Rules / validation:**
  - Only `submitted` applications can be approved or rejected. Rejecting needs a reason, which the user sees.
  - Adding a user needs a mobile number and personal details. The user supplies photos, face scan and the rest in the app.
  - Edits follow the same checks as the app (age, PAN, amounts). NID and TDS data can be edited only after the user uploads the photo.
  - Deactivating a user signs them out and blocks every login until reactivated. Deleting removes the user, all details and all photos for good. A user with a borrow or lend request or a credit decision cannot be deleted.
  - KYC photos are shown only to signed-in Reviewers and Admins, through a view that is never cached.
  - Every change is written in the audit log: see `features/06-audit-log.md`.
