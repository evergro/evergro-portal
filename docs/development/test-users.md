---
title: Test users for hand and browser checks
---
`scripts/seed_test_users.sh [site]` makes three people on a `.local` site (it refuses any other site) and is safe to run twice. No password is stored anywhere.

| Person | Email | What they have |
| :--- | :--- | :--- |
| New customer | `qa-new-customer@example.com` | Nothing yet. Sign up as this person at `/offer/e2e-conversation` (questions, measuring, price, sign-up) so the real flow makes the Lead, Customer and login. `scripts/seed_test_users.sh evergro.local --reset-new-customer` clears them to walk the flow again |
| Existing customer | `qa-existing@example.com` | A portal login, the customer "Customer 14 Qa Existing Road", one active weekly Standard plan, a paid and an open invoice, four completed and several upcoming visits, a priced property and no saved card |
| Staff | `qa-staff@example.com` | A Desk login with System Manager, Sales Manager, Sales User, Accounts Manager and Accounts User |

To log in without a password, run `bench --site evergro.local execute portal.tests.dev_session.make_session --kwargs '{"user": "qa-existing@example.com"}'` and set the last line it prints as the `sid` cookie. Remove it afterwards with `portal.tests.dev_session.delete_session`. For a password login (Playwright), export `QA_EXISTING_PASSWORD` and `QA_STAFF_PASSWORD` in the shell before running the script.

The script also sets the setting `quote_follow_up_agent` to the staff user when it is empty, so a sign-up does not log "Drawing check has no agent". Set the real agent in Evergro Portal Settings on production.

Run the backend tests on a test site (`test-portal.local`), not on `evergro.local`. ERPNext's test setup writes the root customer group and territory into Selling Settings on whichever site runs the tests. The portal puts its own defaults back after that (`before_tests`), but a test run still writes other data to the site.
