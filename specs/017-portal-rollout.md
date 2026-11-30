# Portal rollout

Date: 2026-11-30
Status: **Draft.** Phases 1 to 5 run back to back on `evergro.local`. The real invites go out only after the owner names the pilot (question 1).

## Problem

No real customer has a portal login. On production 28 customers are enabled, 24 have a subscription, and only one customer has a portal user (checked 2026-11-30, counts only). Nothing says how an existing customer gets a login, how staff see who is missing one, or how a customer is asked to save a card.

## Goal

- Staff see, for every customer, whether they can use the portal: no email, ready to invite, invited, or active.
- Staff choose customers and invite them in one action. Each gets a login and one email in Evergro's words, with a link to set a password and a link to save a card.
- Running it again never makes a second login and never sends a second email, unless staff ask to send it again.
- Staff can list the customers without an email, get one by phone or WhatsApp, add it to the customer and invite them.
- A pilot customer who logs in sees real visits on Schedule, because staff logged them by hand.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | How a login is made (owner, 11.2) | Standard Frappe. A `User` with `user_type = Website User` and the role `Customer`, from the customer's primary `Contact` email (`Contact.email_id`). The link is a `Portal User` row on the `Customer`, as spec 003 expects. Saving the customer with the new row also links the `Contact` (ERPNext does this). No custom signup page |
| 2 | The email | Frappe's own set-password mail (`User.send_login_mail` with the `new_user` template and the link from `_reset_password`), with Evergro's wording from an `Email Template` named `Portal Invite`, shipped as a fixture. It is passed as `custom_template`, so staff welcome emails (System Settings `welcome_email_template`) are not changed. It is queued, not sent in the request |
| 3 | The card (owner, 1.5) | The email has a second link to the portal's card screen, `/portal/account/payments/card` (spec 009). A guest who opens it is sent to `/login` and back (spec 001). No separate save-card link and no new payment code |
| 4 | Who is invited | A list of customer names the caller gives. The code knows no pilot names. The same code serves the pilot and all subscribers |
| 5 | Status is computed, never stored | `No email` (no valid primary Contact email and no portal user), `Ready to invite` (an email, no portal user), `Invited` (a portal user who has never logged in, `User.last_login` empty), `Active` (a portal user who has logged in). Nothing new is stored, so nothing can drift. Only enabled customers are listed |
| 6 | Safe to run twice | Per customer: `Invited` and `Active` are skipped with the reason. A login that already exists for the email is reused (a `Website User` or any enabled user), never duplicated. If it has logged in before it is only linked and gets no email. If it has never logged in it gets the invite. Two customers with the same email share one login (one email in total) |
| 7 | Send again | `resend=True` sends a new set-password link to a customer who is `Invited`. Nothing else changes. It never applies to `Active` or `Ready to invite` |
| 8 | Where staff do it | A script report **Portal Rollout** (module Evergro, ships in the app) lists customers, status and filters. A bulk action **Invite to portal** on the Customer list calls the whitelisted `portal.api.rollout.invite_customers`. The same service runs from the bench: `bench --site <site> execute portal.services.rollout.invite_customers --kwargs "{'customers': [...]}"` |
| 9 | Permission | Staff with the `System Manager` role only (`frappe.only_for`). The rollout creates logins, so it is not for every staff role. No `allow_guest` |
| 10 | Batch behaviour | One failing customer does not stop the others. Each customer runs in a savepoint, a failure rolls back that customer only and is returned as `Failed` with the message. A failure is never swallowed: the caller sees it and it is logged without personal data |
| 11 | Customers without an email (owner, 11.3) | The report lists them with their phone number (staff only). Staff get the email by phone or WhatsApp, set it on the customer's primary Contact, and invite them like the others. No guessing, no import |
| 12 | Visits before the crew app (owner, 11.4) | Staff log the pilot's `Service Visit`s by hand in Desk (guide `add-a-service-visit.md`). The report shows each customer's count of upcoming visits and the next date, so staff see who still has nothing to show before inviting. The invite does not block on it, it only reports it |
| 13 | Pilot names (owner, 11.1) | Open. The invites go out only after the owner names the pilot. Dev only uses `example.com` customers. Nothing here sends to a real customer, and production is never touched by this branch |
| 14 | New fields or doctypes | None. The invite time is not stored (`User.creation` and `last_login` are enough). An `Email Template` record and a `Report` are standard doctypes |

## Data

No new doctype or custom field. Records the app now ships:

| Record | Why |
| :--- | :--- |
| `Email Template` `Portal Invite` (fixture) | Evergro's wording for the welcome mail. Arguments: `first_name`, `link` (set password), `card_url`, `site_url` |
| `Report` `Portal Rollout` (script report, module Evergro) | The list of customers and their status. Columns: customer, status, email present, mobile, upcoming visits, next visit, saved card |

The report reads `Customer`, `Contact`, `Portal User`, `User` (only `last_login`), `Service Visit` and `Paystack Customer Authorization` (only the `customer` field, never `authorization_code`). It lists a customer's mobile number for staff only. Both go into `specs/data-model.md`.

## Phases

### Phase 0: check the assumptions

- Production, read only, counts only: customers with and without a primary Contact email, with a portal user, visits, cards (see Progress).
- On `evergro.local`: a `Customer` saved with a new `Portal User` row adds the `Customer` role and links the Contact. `send_login_mail` with a custom template queues an Email Queue row. A new user's link opens `/update-password`.

### Phase 1: see who can use the portal

- Build: `portal/services/rollout.py` with `get_rollout_rows(customers=None)` and the status rules (Decision 5). The **Portal Rollout** script report with a status filter and a `Subscribers only` filter.
- Automatic: unit tests for each status, a customer with two portal users, a disabled customer left out, an invalid email, and that the report never fetches `authorization_code`.
- By hand: open **Portal Rollout** in Desk on `evergro.local`, filter **No email**, take a light screenshot.

### Phase 2: invite one customer

- Build: `invite_customers(customers, resend=False)` in the service, the `Portal Invite` fixture, `bench execute` use.
- Automatic: unit tests. A ready customer gets one `User` (Website User, role `Customer`, the `Portal User` row, the Contact linked) and one Email Queue row to that address with both links. A second call changes nothing and queues nothing. `resend=True` queues one more for an invited customer only. An existing logged in login is linked without an email. Two customers with one email get one user and one email. A failing customer is reported and the others succeed. Non `System Manager` is refused.
- By hand: invite a demo customer with an `example.com` email. Read the queued email. Open the set-password link, set a password, log in, land on the portal Home, open the card link.

### Phase 3: invite from Desk

- Build: `portal/api/rollout.py` (`invite_customers`, `get_rollout_status`), `public/js/customer_list.js` with the bulk actions **Invite to portal** and **Send invite again** (hooked by `doctype_list_js`), a result dialog listing each customer and outcome.
- Automatic: API tests for permission, a customer name that does not exist, and the response shape.
- By hand: select two demo customers on the Customer list, run the action, see the dialog, run it again and see "Already invited". Screenshot.

### Phase 4: visits and cards before the invite

- Build: the report columns upcoming visits, next visit and saved card (the saved card is a yes or no), and a section in `add-a-service-visit.md` for logging the pilot's visits.
- Automatic: a test that a `Service Visit` created by a staff user for a customer appears in that customer's Schedule (`get_visits`) and in the report's upcoming count.
- By hand: log a visit in Desk for a demo customer, log in as them, see it on Schedule. Screenshot.

### Phase 5: the runbook

- Build: the staff guide `docs/guides/invite-customers-to-the-portal.md` (list, no email, invite, send again, what the customer gets), the customer side in `log-in-and-out.md` if it differs, `docs/reference/api.md`, `specs/data-model.md`, `ARCHITECTURE.md`, `specs/README.md`, the tree, and the owner's ordered steps for production in Progress.
- Automatic: `ruff`, Vitest, typecheck, and the full backend suite on `test-portal.local`.
- By hand: follow the guide start to finish on `evergro.local` as a new staff member would.

## Tests

- Unit: every status and rule in Decisions 5 to 7 and 10, in `portal/tests/test_rollout.py` and `test_rollout_api.py`.
- Playwright: the invited customer sets a password from the email link and sees Home and Schedule (`e2e/rollout.spec.ts`), seeded through `portal.tests.e2e_seed`.
- Not tested automatically: that a real mail provider delivers it. Dev mutes email, so the check is the Email Queue row.

## Out of scope

- Sending the real invites. The owner does it, after naming the pilot.
- A WhatsApp invite (workstream 10 does not exist yet).
- Guessing or importing missing emails.
- A custom signup page, passwordless login or a magic link.
- The crew app (`evergro_field`) and any automatic creation of visits.
- Telling the owner when a customer saves a card. The report shows it.
- Changing staff welcome emails.

## Open questions

1. **Owner:** who is in the pilot (11.1)? Nothing goes out until then.
2. How long should the set-password link last? Frappe's System Settings `reset_password_link_expiry_duration` decides. Phase 0 records today's value on production. A long invite window, such as 7 days, is friendlier than the default if it is shorter. Staff can always send again.

## Progress

- 2026-11-30: Spec written with the owner's decisions 11.2, 11.3, 11.4 and 1.5. Production counts (read only, 2026-11-30): 28 enabled customers, 24 with a subscription (19 with a primary email, 5 without), 22 with a primary Contact email in all, 2 with no primary Contact, 1 customer with a portal user and that one has logged in, 0 visits, 4 customers with a saved card (3 of them subscribers). One email is shared by two customers. One email already belongs to a user. System Settings has no `welcome_email_template`.
