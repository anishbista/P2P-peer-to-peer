# Demo script: 10 minutes

You show how Sita borrows NPR 200,000 from eight people, how her loan is paid back, and what happens when another borrower, Maya, stops paying.

**You need:** one computer with the staff portal, one phone with the app, and the project running as in the [main README](../README.md). You play Sita and the lender Prakash on the phone. Seven other lenders act by themselves when you click a button.

**Words in quotes** are what you tap or click. **Say** is a suggestion.

## Once, on the day before

1. In the portal, open "Staff", then "Add staff". Add a second person, for example `finance`, with the role Finance. You need two people to write a loan off. Staff accounts stay after a reset.
2. Do the whole script once, and speak. Every click below was tried twice in a row on a real phone. The 10 minutes are a plan: only a rehearsal shows your own speed. If it takes too long, leave out the try with NPR 30,000 and the look at "Escrow".

## 10 minutes before the audience comes

1. Log in to the portal with your Admin account. Open "Demo tools".
2. Click "Reset demo…", then "Reset demo". Wait for "The demo is back at the start."
3. Click "Prepare Maya's loan". Wait for "Maya's loan is paid out."
4. Open the portal in a **second browser, or a private window**, and log in as `finance`. Leave it open.
5. On the phone, close the app and open it again. The reset has signed everyone out, so the first page shows "Enter your mobile number". Choose English and tap "Already approved? Log in with password". Log in as **Sita**: `9790000101`, password `demo-himal-2083`.
6. Look at the terminal of `send_outbox --watch`. It is quiet when all is well. If you see a new command line below its last text, it has stopped: start it again.

| Person | Mobile number | Role in the script |
| --- | --- | --- |
| Sita | 9790000101 | Borrows, and pays on time |
| Prakash | 9790000201 | Lends to Sita |
| Hari | 9790000206 | Lends to Sita and to Maya |

The password of all three is `demo-himal-2083`. Every code is `123456`.

**To change the person on the phone:** go back to the home screen, "Profile", scroll down, "Log out", "Use another number", "Already approved? Log in with password".

---

## Minute 0 to 2: Sita asks for a loan (phone)

1. Tap + at the bottom. The form to borrow opens. Type `200000`, then choose "12 months" and "Home repair". Tick the box. "See what it costs".
   > **Say:** Sita sees the full cost before she sends anything: NPR 17,583.18 a month, NPR 10,998.15 interest in total, and a fee of NPR 4,000. The interest is 10% a year, the highest that the Civil Code allows.
2. "Send request".
   > **Say:** Twenty-five rules were checked in a second: credit history, income, bank account. Sita is approved with grade A. No staff member was needed. Someone without a credit history would go to a person.

## Minute 2 to 4: Prakash lends (phone)

1. Change to **Prakash**, `9790000201`.
2. Tap +, then "Lend". Type `100000`, then choose "B or better: good" and "24 months". Tick the box. "Send request".
3. "Loans that fit", then Sita's loan. Scroll down slowly.
   > **Say:** A lender sees a first name, the purpose and how strong each part of the score is. Never a phone number, an address or an income.
4. Type `30000`, tick the box, "Pledge". The app refuses.
   > **Say:** Nobody can lend more than NPR 25,000 to one person. So one bad loan never ruins anyone.
5. Change it to `25000`, "Pledge", and "Pledge" again.
   > **Say:** Look at the red text. We say it at every step: you can lose this money.

## Minute 4 to 6: everyone signs (computer and phone)

1. **Computer:** Demo tools, "Let the other lenders act". It says "7 pledged".
   > **Say:** Seven other people have joined. The loan is full.
2. **Phone, still Prakash:** go back to the home screen. "My pledges", Sita's loan, "Read and sign", "Read the agreement". Scroll, then "Back".
   > **Say:** One agreement for all nine people, in English and Nepali. Lenders know each other only as numbers.
3. Tick the box, "Send me a code", type `123456`, "Sign".
4. **Computer:** "Let the other lenders act". It says "7 signed the agreement".
5. **Phone:** change to **Sita**. "Requests", her request, "Read and sign", "Read the agreement", "Back". Tick, "Send me a code", `123456`, "Sign".
   > **Say:** Until now no money has moved. It cannot, before the last signature.

## Minute 6 to 7: the money moves (phone and computer)

1. **Phone, still Sita:** "Back". "Pay the fee of NPR 4,000". The app asks for her bank account: choose "Nabil Bank", type `01234567890123`, tick the box, "Save and continue". Then "Pay".
   > **Say:** We ask for the bank account only now, when money moves. It must be in her own name, and nobody at our company sees the whole number.
2. **Computer:** "Let the other lenders act". It says "7 sent their money". Open "Escrow".
   > **Say:** NPR 175,000 waits in an escrow account. The platform never owns this money, and it may stay for one day at most. One share is missing.
3. **Phone:** change to **Prakash**. "My pledges", Sita's loan, "Send NPR 25,000 now". His bank account: "NMB Bank", `98765432109876`, tick, "Save and continue". Then "Send". It says "Lent".
   > **Say:** With the last share, Sita is paid at once. If one share had failed, everyone would have their money back.

## Minute 7 to 8: seven months pass (computer and phone)

1. **Computer:** Demo tools. Click "Next month" **seven times**. Wait each time for "The date moved by a month."
   **Only from August to October:** open "Late loans". If Maya is not "Defaulted" yet, click "Next day" until she is, at most twice. Three months with February in them are too short.
2. **Phone, still Prakash:** go back to the home screen, "Earnings".
   > **Say:** Prakash has NPR 15,385.29 back, divided to the paisa. "Still to come" is not a promise, and we say so.
3. **Computer:** "Dashboard".
   > **Say:** Two loans run, and one is late. The daily check compares every loan with the core banking system. All good.

## Minute 8 to 10: Maya stops paying (computer and phone)

1. **Computer:** "Late loans", then Maya. She is 91 days late, or one or two more.
   > **Say:** Maya paid three times and stopped. The app reminded her once a week, politely, and never called her family.
2. Type a reason, "Ask to write off". Try nothing more: there is no button to approve it.
   > **Say:** One person alone cannot give a loan up. Not even the Admin.
3. In the **second window**, as `finance`: "Late loans", Maya, "Approve the write-off".
   > **Say:** The loss is NPR 75,925.71. The platform does not pay it. The lenders do, each by their share.
4. **Phone:** change to **Hari**, `9790000206`. "Earnings".
   > **Say:** Hari lost NPR 18,981.43 with Maya, and he sees it plainly. If Maya pays later, he gets his part.

> **To finish:** Everything outside is a stand-in: the bank, the credit bureau, the ID register. The rules, the agreement, the division of every paisa and the books are real. What is missing before real people can use it is mostly not software: a legal basis, a partner bank, and a lawyer.

---

## If there are questions

| Question | Show |
| --- | --- |
| What if a lender's transfer fails? | Tell Sarita's story: she has too little money, so everyone is refunded. Nothing to click, but [Funding and payout](features/18-funding-and-payout.md) explains how to try it another time |
| How is the credit decision made? | Portal, "Credit rules", "Try a person". Choose Ramesh and click "Run the rules": declined at 10%. Choose "Scenario: cap lifted" and click again: approved |
| What if a service is down? | Demo tools, "Fail on purpose" |
| How are your loans doing? | App, "How our loans are doing". It needs no login |
| What is real here? | [What is mock](WHAT_IS_MOCK.md) |
| When can we start? | [Before going live](BEFORE_GOING_LIVE.md) |

## If something goes wrong

| What you see | What to do |
| --- | --- |
| "The other lenders have nothing to do now." | It is your turn on the phone: Prakash or Sita has the next step |
| "Lenders have promised the whole amount" does not appear | Go back and open the page again. The app does not refresh by itself |
| "Your payment table is being prepared." | `send_outbox --watch` does not run. Start it |
| "Wait a minute before requesting another code." | Wait a minute |
| The dashboard shows only one loan | Sita's loan was not paid out. Finish minutes 0 to 7 first |
| "Could not compare everything" | A change is still on its way. Click "Check now" again after half a minute |
| Anything else | Do steps 2 to 6 of "10 minutes before" again |

## To show everything without this script

Portal, "Demo tools": "Reset demo…", then "Make the two accounts". After up to 6 minutes, log in as Bishal (`9790001177`) or Niraj (`9790001165`). What each of them shows: [Demo tools](features/11-demo-tools.md). Before you do this script again, reset the demo: that also deletes the data of these two accounts.

## For developers

`backend/demo/tests/test_demo_script.py` does the same clicks twice in a row, with a reset in between. Change the script and the test together.
