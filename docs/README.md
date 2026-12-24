# P2P lending platform — feature list

A peer-to-peer lending demo for Nepal. Fake people, fake money, mock services. See `docs/BUILD_STEPS.md` for the build order.

## Features

| Feature | Status | Who uses it | Where |
| --- | --- | --- | --- |
| [Onboarding (KYC)](features/01-onboarding.md) | Done | New users | Mobile app |
| [User approval](features/02-user-approval.md) | Done | Reviewer (staff) | Web portal |
| [Account login](features/03-account-login.md) | Done | Approved users | Mobile app |
| [Roles and access](features/04-roles-and-access.md) | Done | Admin (staff) | Web portal |
| [Platform settings, scenario and Demo label](features/05-platform-settings.md) | Done | Admin (staff) | Web portal |
| [Audit log](features/06-audit-log.md) | Done | Auditor, Admin (staff) | Web portal |
| [API basics](features/07-api-basics.md) | Done | Developers | `/api/docs/` |
| [Mifos connection and outbox](features/08-mifos.md) | Done | Finance, Admin (staff) | Web portal |
| [Mifos customers](features/09-mifos-customers.md) | Done | By itself, when Reviewer approves | Web portal |
| [Outside services and consent](features/10-outside-services.md) | Done | New users, Borrower, Lender | Mobile app |
| [Demo tools: people, clock, failures, reset](features/11-demo-tools.md) | Done | Admin (staff) | Web portal |
| [Credit decisions (CDE) and its rules](features/12-credit-decisions.md) | Done | Admin (staff) | Web portal |
| [Borrow and lend requests](features/13-borrow-and-lend-requests.md) | Done | Borrower, Lender | Mobile app |
| [Requests waiting for staff](features/14-requests-waiting.md) | Done | Reviewer, Admin (staff); Borrower and Lender answer questions | Web portal, mobile app |
| [Messages in the app](features/15-messages.md) | Done | Borrower, Lender | Mobile app |
| [Listings and pledges](features/16-listings-and-pledges.md) | Done | Lender, Borrower | Mobile app |
| [Agreement and signing](features/17-agreement-and-signing.md) | Done | Borrower, Lender | Mobile app |
| [Funding and payout](features/18-funding-and-payout.md) | Done | Borrower, Lender, Finance (staff) | Mobile app, web portal |
| [Repayment and sharing it out](features/19-repayment.md) | Done | Borrower, Lender, Finance (staff) | Mobile app, web portal |
| [Late loans, default and loss](features/20-late-loans.md) | Done | Borrower, Lender, Reviewer, Finance (staff) | Mobile app, web portal |
| [Dashboard, daily check, public figures and downloads](features/21-dashboard-and-daily-check.md) | Done | Reviewer, Finance, Auditor (staff); everyone | Web portal, mobile app |
| [Complaints](features/22-complaints.md) | Done | Users; Reviewer, Finance (staff) | Mobile app, web portal |
| Full demo and guides | Planned (step 14) | Everyone | — |
