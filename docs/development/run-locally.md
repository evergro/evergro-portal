---
title: Run it locally
---
This page gets the portal running on your computer, with Frappe on port 8000 and the Vue dev server on port 8080.

## 1. Before you start

- A Frappe v15 bench at `~/frappe-bench` with ERPNext, `frappe_paystack` and `portal` installed on the site `evergro.local`.
- `evergro.local` in your hosts file, pointing at the machine that runs the bench.
- Node and npm.
- `developer_mode` on. It is set in `sites/common_site_config.json` on the dev bench. The dev server needs it to get the CSRF token (see step 3).
- A test customer with a portal login. Ask a team member for one. Never use a real customer's login.

## 2. Start Frappe

1. Run `cd ~/frappe-bench && bench start`.
2. Open `http://evergro.local:8000`. You see the Evergro landing page.

## 3. Start the Vue dev server

1. Run `cd ~/frappe-bench/apps/portal/frontend && npm install`.
2. Run `npm run dev`.
3. Log in at `http://evergro.local:8000/login` with the test customer.
4. Open `http://evergro.local:8080/portal`. Changes you save in `frontend/src/` show at once.

The dev server sends `/api`, `/login`, `/app`, `/desk`, `/assets`, `/files` and `/private` to Frappe on port 8000, so the session cookie works on both ports. Before it mounts the app, the page calls `portal.www.portal.index.get_context_for_dev` to get the CSRF token that the built page gets from Jinja.

> **Warning:** If you open the dev server at a host other than `evergro.local` you see "Blocked request. This host is not allowed". Add the host to `server.allowedHosts` in `frontend/vite.config.ts`.

## 4. Build for Frappe

1. Run `bench build --app portal` in the bench. It writes the app to `portal/public/portal/`. Git ignores that folder, so the build happens on the server, not in the repo. Until it runs, `/portal` shows "Frontend not built yet".
2. Run `bench --site evergro.local clear-cache` and `bench --site evergro.local clear-website-cache`, so the page picks up the new file names.

> **Note:** `bench setup requirements --node` (and `bench get-app`) run `yarn install` in the app, which runs `npm ci` in `frontend/`. If it stops with `EALLOWSCRIPTS: --allow-scripts is not allowed in project-scoped installs`, your `~/.npmrc` has an `allow-scripts=` line. Yarn passes it on to npm, and npm refuses it there. Remove the line or run `npm ci` in `frontend/` yourself. A Docker image has no such file.
3. Open `http://evergro.local:8000/portal`. This is the version customers get.

Always test the built version before you say a change is done. The dev server and the build differ in their base path and boot data.

## 5. Run the tests

1. In `frontend/`, run `npm test` for the component tests (Vitest).
2. Run `npx playwright install chromium` once, then `npm run test:e2e` for the browser tests. They need logins, which come from environment variables or from the file `~/.config/evergro/e2e.env` (outside the repo, `chmod 600`; set `E2E_ENV_FILE` to use another path). The staff test uses `E2E_STAFF_EMAIL` and `E2E_STAFF_PASSWORD`. The customer tests use `E2E_CUSTOMER_EMAIL`, `E2E_CUSTOMER_PASSWORD` and `E2E_CUSTOMER_NAME`. `E2E_CUSTOMER_NAME` is the person's name and `E2E_CUSTOMER_CUSTOMER_NAME` the customer's. The switch tests use a person with two customers: `E2E_MULTI_EMAIL`, `E2E_MULTI_PASSWORD`, `E2E_MULTI_NAME` (the person), `E2E_MULTI_FIRST_CUSTOMER` (the customer that is first by name) and `E2E_MULTI_SECOND_CUSTOMER`. `E2E_NOCUSTOMER_EMAIL` and `E2E_NOCUSTOMER_PASSWORD` are a login with no customer. A test that needs a login that is not set is skipped. Never put a password in a file in the repo.
3. The schedule tests need demo visits. Set `E2E_CUSTOMER_EMAIL=e2e-schedule@example.com`, `E2E_CUSTOMER_PASSWORD`, `E2E_OTHER_EMAIL=e2e-other@example.com` and `E2E_OTHER_PASSWORD` in the env file, then run `bench --site evergro.local execute portal.tests.e2e_seed.seed_schedule` with those variables exported (`set -a; . ~/.config/evergro/e2e.env; set +a`). It makes two demo customers and 20 visits around today, and running it again makes them afresh. To give an existing test customer the same visits, run `bench --site evergro.local execute portal.tests.e2e_seed.seed_customer_visits --kwargs "{'customer': 'Gomolemo'}"`. Only on a `.local` site.
4. The profile and password tests change their login's phone and password, so they have a login of their own: set `E2E_PROFILE_EMAIL=e2e-profile@example.com`, `E2E_PROFILE_PASSWORD` and `E2E_PROFILE_NAME="Profile Tester"`, then run `seed_profile` the same way. Running it again puts the phone, birthday and password back. For the switch tests and the screenshots, set `E2E_MULTI_EMAIL=e2e-multi@example.com`, `E2E_MULTI_NAME="Alex Demo"`, `E2E_MULTI_FIRST_CUSTOMER="Demo Estate"`, `E2E_MULTI_SECOND_CUSTOMER="Demo Gardens"`, `E2E_NOCUSTOMER_EMAIL=e2e-nocustomer@example.com` and both passwords, then run `seed_accounts`.
5. Before the end-to-end walk-through (spec 040), run `bench --site evergro.local execute portal.tests.walkthrough_seed.seed`. It disables the offer items an early seed left on dev sites (so the offer shows each add-on once) and makes the Desk user `walkthrough-staff@example.com` with no password. Running it again changes nothing. The payments test that edits the payer details puts them back when it ends.
4. Run `bench --site evergro.local run-tests --app portal` for the backend. If it says "Testing is disabled for the site", run `bench --site evergro.local set-config allow_tests true`.

> **Note:** On a server without a desktop, Chromium needs the `libasound2t64` package (`sudo apt install libasound2t64`). Without it the browser tests fail with "error while loading shared libraries: libasound.so.2".

## Related pages

- [First contribution](first-contribution.md)
- [How it works](../introduction/how-it-works.md)
