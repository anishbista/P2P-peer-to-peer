# LOS: the loan origination system

The LOS takes a request from the first tap to the moment the borrower is paid. After that, Mifos and the `loans` app look after the loan.

It is a part of our Django project (app `los`), not separate software. Apache has its own LOS project for Fineract, but in December 2026 it was still a proof of concept, without document upload, ID checks or two-step staff approval.

## Who does what

| Part | Job |
| --- | --- |
| **LOS** | Runs the process: collects the request, asks the CDE, asks staff if needed, moves it to the next stage |
| **CDE** | Answers one question for the LOS: is this borrower acceptable? |
| **Staff** | Decide only the cases that need a person |
| **Mifos** | Keeps the loan and the books after the borrower is paid |

The LOS never scores anyone, and the CDE never changes a status.

## The three approvals

| Approval | When staff must act |
| --- | --- |
| **New user** (built) | As it works today |
| **Borrow request** | Only when needed, see below |
| **Lend request** | Only when needed, see below |

An admin can switch either request type to `ALWAYS` in the settings `borrow_approval_mode` and `lend_approval_mode`. The start value is `WHEN_NEEDED`.

## Borrow request

A borrower asks for an amount, a length and a purpose.

| CDE result | Amount | What the LOS does |
| --- | --- | --- |
| Approve | Up to `auto_approve_borrow_up_to` (Rs 300,000) | Lists it at once. No staff |
| Approve | Above that | Sends it to staff |
| Review | Any | Sends it to staff |
| Decline | Any | Declines it, with reasons. No staff |

```mermaid
stateDiagram-v2
  [*] --> SUBMITTED
  SUBMITTED --> LISTED: approved, no staff needed
  SUBMITTED --> IN_REVIEW: staff needed
  SUBMITTED --> DECLINED: CDE declines
  IN_REVIEW --> NEEDS_INFO: staff ask a question
  NEEDS_INFO --> IN_REVIEW: borrower answers
  IN_REVIEW --> LISTED: staff approve
  IN_REVIEW --> DECLINED: staff decline
  LISTED --> SIGNING: fully pledged
  LISTED --> EXPIRED: listing time ends
  SIGNING --> FUNDING: everyone signed
  SIGNING --> EXPIRED: someone does not sign
  FUNDING --> PAID_OUT: borrower paid, loan opened
  FUNDING --> REFUNDED: a transfer fails or comes too late
```

A borrower can have as many open requests as the setting `max_open_borrow_requests` allows. It starts at 1. If there are more, they count together towards the borrowing limit and the share of income.

If a service or Mifos does not answer, the request stays `SUBMITTED` and nothing is decided. The person can try again or cancel. The same is true for lend requests.

Everyone has `signing_days` (3) to sign, with a reminder each day. A request reaches `FUNDING` only when everyone has signed and the file is unchanged.

The borrower can cancel (`CANCELLED`) at any point before `FUNDING`. In `FUNDING` the borrower adds a bank account and pays the fee first, then the lenders send their shares, each within `funding_days` (2). When a request reaches `PAID_OUT`, the LOS is finished and a loan starts.

## Lend request

A lender says how much they want to lend, the lowest grade they accept, and the longest loan they accept. It is a plan, not a payment. **No money moves.**

A lender needs one open lend request before they can pledge. Each pledge uses up part of it. So staff check a lender once, not on every pledge.

The five lend checks belong to the LOS. They are not CDE rules and do not count towards the 25.

| Code | Check | If it fails |
| --- | --- | --- |
| L1 | The user is approved and not blocked | Declined |
| L2 | Money already lent + open requests + this request is within `lender_cap_total` (Rs 1,000,000) | Declined |
| L3 | The amount is at most `auto_approve_lend_up_to` (Rs 300,000) | Staff ask where the money comes from |
| L4 | The bank account name matches the ID by 90% or more | Staff check |
| L5 | The phone is not linked to another account | Staff check |

```mermaid
stateDiagram-v2
  [*] --> SUBMITTED
  SUBMITTED --> OPEN: all checks pass
  SUBMITTED --> IN_REVIEW: L3, L4 or L5 fails
  SUBMITTED --> DECLINED: L1 or L2 fails
  IN_REVIEW --> NEEDS_INFO: staff ask a question
  NEEDS_INFO --> IN_REVIEW: lender answers
  IN_REVIEW --> OPEN: staff approve
  IN_REVIEW --> DECLINED: staff decline
  OPEN --> USED_UP: all of it is pledged
  OPEN --> EXPIRED: 30 days pass
  OPEN --> CANCELLED: lender cancels
  USED_UP --> OPEN: a pledge comes back
  USED_UP --> EXPIRED: a pledge comes back after the 30 days
```

The lender can also cancel before the request is `OPEN`. Check L4 needs the lender's consent, like every check of a person.

If a pledge ends without a loan, its amount goes back to the lend request. Pledges stay when their lend request is cancelled or expires, and still count towards `lender_cap_total`.

### Matching

The app suggests listings that fit the lend request. A loan must fit the grade and length of an open lend request before the lender can pledge. **The lender must confirm each one.** Never pledge automatically. India's rules require each lender to approve each borrower, and Nepal may follow.

## The staff queue

One page in the web console, "Requests waiting", holds both kinds of request, oldest first.

- Each item shows the type, person, amount, **why it needs a person**, and how long it has waited.
- Actions: approve, approve a smaller amount, ask a question, decline. A reason is required.
- Staff can never approve past a failed CDE STOP rule, L1 or L2.
- Staff cannot decide their own request.
- Staff cannot approve a borrower with grade D.
- A borrower with no credit history can be approved up to `starter_limit_no_history` (Rs 50,000).
- If a CDE result is older than `decision_valid_days`, run it again before approving. The same when the scenario was switched since.

## Documents

Borrowers can add proof of income, and lenders proof of where money comes from, when staff ask. Accept PDF and photos up to 5 MB. Keep them in private storage, and record who opened each file.

## Correct results for the demo people

| Person | Request | What the LOS should do |
| --- | --- | --- |
| Sita | Borrow Rs 200,000 | List it at once |
| Maya | Borrow Rs 100,000 | List it at once |
| Nirmala | Borrow Rs 400,000 | Staff: the amount is large |
| Anita | Borrow Rs 50,000 | Staff: no credit history |
| Ramesh | Borrow Rs 150,000 | Decline at the 10% cap. List it when the cap is lifted |
| Bikash | Borrow Rs 100,000 | Decline: blacklisted, low score |
| Prakash | Lend Rs 100,000 | Open at once |
| Laxmi | Lend Rs 400,000 | Staff: ask where the money comes from |
| Nabin | Lend Rs 100,000 | Staff: phone linked to another account |
| Kamal | Lend Rs 1,200,000 | Decline: over the lender limit |

Kiran is stopped during sign-up, so he cannot make a request. The same results are in `seed/demo_people.json`: `los_status` for borrowers and `expected.status` for lenders.
