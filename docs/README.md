# P2P lending platform — feature list

A peer-to-peer lending demo for Nepal. Fake people, fake money, mock services. How to start it is in the [main README](../README.md). [How it works](guides/how-it-works.pdf) explains the whole platform in 8 pages (PDF). [What is mock](WHAT_IS_MOCK.md) and [Before going live](BEFORE_GOING_LIVE.md) say what is missing for real use. [The demo on a server](HOSTING.md) says where it runs and how to look after it.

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
| [Dashboard, daily check, public figures and downloads](features/21-dashboard-and-daily-check.md) | Done | Reviewer, Finance (staff); Auditor only downloads the audit log; everyone sees the public figures | Web portal, mobile app |
| [Complaints](features/22-complaints.md) | Done | Users; Reviewer, Finance (staff) | Mobile app, web portal |
| [Staff portal: menu and search](features/23-staff-portal.md) | Done | All staff | Web portal |
| [Bank account of a user](features/24-payment-accounts.md) | Done | Borrower, Lender; staff see it | Mobile app, web portal |
| [Check my limit: score and borrowing limit](features/25-borrowing-limit.md) | Done | Borrower | Mobile app |
| [Home screen of the app](features/26-app-home.md) | Done | Borrower, Lender | Mobile app |
| [Bank balances of the users](features/27-bank-balances.md) | Done | Admin (staff) | Web portal |
| [Two looks: Danphe and Blue](features/28-looks.md) | Done | Everyone | Mobile app, web portal |
| [Demo script](DEMO_SCRIPT.md) and guides for [borrowers](guides/borrower.md), [lenders](guides/lender.md) and [staff](guides/staff.md) | Done | Everyone | — |
