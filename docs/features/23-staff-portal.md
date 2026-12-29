# Staff portal: menu and search

**Status:** Done
**Last updated:** 2026-12-24
**Used by:** All staff
**Where:** Staff web portal, on every page

## What it does

The bar on the left holds all pages a staff member may open, in groups, and shows what waits for them. The search at the top finds people, requests and loans from every page.

## How to use it

**Menu**
1. Click a page on the left. The page you are on has a copper line.
2. A number beside a page means that something waits for you there.
3. On a small screen, click the button with three lines to open the menu.

**Search**
1. Click into the search at the top, or press the key `/`.
2. Type a name, a mobile number, the first letters of a loan or request number, or a number from the audit log such as "User 12". Press Enter.
3. Click a result to open it.

## The rules

- The palette button at the top changes the [look](28-looks.md) of this browser.
- Everyone sees only the pages of their [role](04-roles-and-access.md).
- The search shows users and requests to Reviewers, and loans to Reviewers and Finance. An Admin finds all. An Auditor has no search, only the one on the audit log.
- Only who may open the users finds a person by their National ID number.
- It needs at least 2 letters or digits, and shows the first 10 of each kind.

**What the numbers mean**

| Page | The number |
| --- | --- |
| Requests | Requests that wait for staff |
| Users | Applications that wait for review |
| Late loans | Write-offs that someone else asked for, so you may decide |
| Complaints | Complaints without an answer |
| Mifos | Changes that Mifos refused |
| Daily check | 1 when the last check found a problem |
| Credit rules | 1 when a change by another Admin waits for you |

## What happens behind the scenes

The numbers are counted each time a page opens. Nothing is saved, and a search is not written in the audit log. Opening a file is.

## Real or mock

| Part | Real or mock |
| --- | --- |
| Menu, numbers, search | Real |

## When something goes wrong

| What the person sees | Why | What to do |
| --- | --- | --- |
| "Nothing was found for ..." | No match, or your role may not see it | Type less of the name, or ask a colleague with that role |
| A page is missing in the menu | Your role does not have it | Ask an Admin |
| "There are no pages for your role yet." | You have no role | Ask an Admin |

## Try it with a demo person

Type `maya` into the search, or `9790000106`. You find Maya Demo, her request and her loan.

## For developers

- Code: `backend/templates/base.html` (the frame), `backend/portal/navigation.py` (pages, groups and numbers), `backend/portal/search.py`, `backend/portal/templatetags/frame.py`, `backend/static/css/site.css`, `backend/static/js/portal.js`
- A new page needs a line in `PAGE_ROLES` (`backend/core/services.py`) and one in `navigation.py`. A test fails if one is missing
- The look is described in [DESIGN.md](../DESIGN.md), "Staff portal"
- Tests: `backend/portal/tests/test_frame.py`

## Changes

- 2026-12-24: The menu moved from the top to the left. New: the search and the numbers.
