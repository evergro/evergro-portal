# Rehearsal on a copy of production, 2026-12-23

The backup of 21 December 14:00 was restored on the dev computer with every email address and phone number replaced, passwords, keys and mail queue emptied, and every connection outside the computer refused. Nothing was sent, charged or changed on production. No names or amounts of customers are kept here.

## What was tried

| Step | Result |
| :--- | :--- |
| `bench migrate` with this branch, twice | Failed the first time (fault 1 below), then passes. The second run changes nothing |
| The next invoice of the 25 running plans | 23 bill what they billed before. One is lower because its first invoice held a once-off clean-up. One cannot be made (production data, below) |
| Moving the old plans to one line, with a package chosen for each as a trial | 23 move at the same price to the cent, 2 wait: they bill every week on a plan called "Once off" |
| A price increase of 8% | Previews, submits and cancels, and leaves no price behind. After the move every old plan is **Custom**, so nobody rises unless **Also raise custom prices** is ticked |
| The scheduled jobs of the portal and frappe_paystack | All run. The bank reconciliation could not reach Paystack, as intended |
| The portal as both customers with a login, a quote link, the public pages | Every page opens |
| Every email | One header and one footer on each, after faults 3 and 4 |

## Faults found and fixed

| # | Fault | Where it was |
| :--- | :--- | :--- |
| 1 | The migrate stopped: a patch saved an Item Price before the app's new field on it existed | This branch |
| 2 | A plan from before the packages whose Item Price names its customer billed the general price instead. One production plan would have billed too little from its next invoice | `main` (phases 0 to 3), not deployed |
| 3 | Password reset, new account and staff notices had a black logo on the dark green header, when the sending Email Account has a **Brand Logo** | `main` (spec 068), not deployed |
| 4 | The old template Confirm Schedule ended with two footers | Production's own template |
| 5 | A price increase could not be submitted: the pavement weed control item has a price per m² but does not list the unit | This branch |
| 6 | A quote line typed as a list ran together on the quote page and in the PDF | `main` |

## Second round, the same evening, after the owner's answers

| Step | Result |
| :--- | :--- |
| `package_migration.choose_standard`, then `run` | All 25 older plans move at the same price to the cent: homes to Standard yard, businesses to Standard property, weekly or biweekly as today. A second run finds nothing |
| The two sites paid per visit, ticked **Every two weeks in winter** | R1,900 a visit before and after. The period from 1 June 2027 is two weeks, the one from 22 September 2027 one week |
| Every email again, 91 of them | The first round only counted headers and footers. Compared letter for letter, 71 had one logo, 19 had two logos and another footer, and the special offers email had a third design. Now all 91 are the same |

One more fault found and fixed: a plan change stopped for a property without a Route Zone.

## Production data to correct by hand

- One plan says 7 days to pay while its customer has no payment terms, so the group's **Due on Receipt** applies and ERPNext refuses the invoice of 21 January 2027. Set the customer's **Payment Terms** to **Net 7 Days**.
- After the move, tick **Every two weeks in winter** on the two plans that are paid per visit (before 1 June 2027).
- A disabled Server Script on CRM Lead holds a Google Maps key in plain text. Delete the script and replace the key.

## Emails checked

One white Evergro header and one footer, no raw Jinja, no "None", no relative links, no "Sent via".

| Group | Emails |
| :--- | :--- |
| Automatic, about money | Invoice with a pay link and its PDF, invoice paid by card, plain invoice, payment received, payment reminders 1, 2 and 3, the invoice replaced with a late fee, card charge notices (invoice and order), payment failed, card saved, card expiring, POS payment link, Pre-pay discount lapsed |
| Automatic, about the plan | Plan changed, paused, resumed, resume reminder, price change, billing day, visit day, visit done, visit moved, service paused, referral reward earned, friend started paying |
| Automatic, quotes and sign-up | Quote sent, accepted, follow-ups on day 1, 3 and 7, enquiry received, waitlist, area opened, sign-up reminder, portal invite, welcome |
| Logins | Password reset, new account, login link, new login, password changed |
| Staff | Assignment, mention, Auto Email Report, WhatsApp daily summary, new fiscal year, a plain system email |
| Sent by hand | Every Email Template that a customer gets, and an email typed in Desk with a PDF |

Not sent in the rehearsal, because production has no record for them: exit interview, material request, retention bonus, training. ERPNext's Email Digest had nothing to send. They all use the same shell.
