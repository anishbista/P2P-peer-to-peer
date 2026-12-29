# Complaints

**Status:** Done
**Last updated:** 2026-12-29
**Used by:** Everyone with an approved account; Reviewer, Finance, Admin
**Where:** Mobile app: "Complaints" under "Profile", and the button beside the bell on the home screen. Staff web portal: "Complaints" in the menu

## What it does

A user tells us in the app what went wrong. A staff member answers, and the user reads the answer in the app.

## How to use it

**User**
1. Tap "Profile", then "Complaints", then "Send a complaint".
2. Choose what it is about, write what went wrong, and tap "Send". You see the day by which we answer.
3. A message tells you when the answer is there. Tap it to read the answer.

**Staff**
1. Open "Complaints". The one to answer first is on top. "Too late" marks those whose last day is over.
2. Click a name, type the answer, and click "Send the answer".

## The rules

- We answer within 7 days ("Days to answer a complaint"). A later change of this setting does not move the date of complaints already sent.
- A complaint has at most 1,000 letters, and so has the answer. No files.
- Each complaint gets one answer, and it cannot be changed. For more, the user sends a new complaint.
- A user sees only their own complaints, and not the name of who answered.
- Nothing happens by itself when the last day is over. The list only shows it.

## What happens behind the scenes

The texts are saved only with the complaint, because they can hold personal details. The audit log keeps that a complaint was sent or answered, and by whom, but not the texts. When a user is deleted, their complaints go too. Users with loans cannot be deleted.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Complaints and answers | Real |
| Messages | Real, but only inside the app |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "This complaint already has an answer." | A colleague was faster | Open "Answered" to read it |
| "Type an answer." | The box was empty | Write something |

## Try it with a demo person

1. Sign in to the app as Sita (`9790000101`) and send a complaint about a payment.
2. In the portal, open "Complaints" and answer it.
3. In the app, open "Messages" and tap the new one.

## For developers

- Code: `backend/complaints/`, pages in `backend/portal/`, `mobile/lib/features/complaints/`
- API: `GET` and `POST /api/complaints/`, `GET /api/complaints/<id>/`
- Tests: `backend/complaints/tests/test_complaints.py`, `backend/portal/tests/test_reports.py`, `mobile/test/features/complaints/complaints_test.dart`
- Settings used: `complaint_days`

## Changes

- 2026-12-29: The [new home screen](26-app-home.md) moved this.
- 2026-12-24: Built in step 13.
