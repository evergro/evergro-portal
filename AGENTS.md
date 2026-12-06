# Evergro Portal

Customer app for Evergro Landscapers. Read the global rules first (`~/.claude/CLAUDE.md`). This file only says what is specific to the portal. Details live in `specs/`, start at `specs/README.md`. How the app is built is in `ARCHITECTURE.md`. How to write the docs is in `DOCS.md`.

## Goal

A customer logs in and, without phoning the office, sees when the crew comes and what they did, manages their card and pays their invoices, and keeps their details up to date.

Everything in `specs/` serves that goal. Open specs are in `specs/`, finished ones in `specs/done/`; the build order is in the newest `specs/decisions-*.md`.

## What it is

A minimal customer app on Frappe/ERPNext v15: few screens, big clear cards, nothing extra (think Naked Insurance). Four tabs: Home, Schedule, Support and Account.

| URL | Who | What |
| :--- | :--- | :--- |
| `/` | Everyone | Public landing page (Jinja, `www/index.html`). It never redirects. Guests see **Log in**, logged-in users see **View dashboard** |
| `/login` | Everyone | The only login. A logged-in user is sent to their dashboard |
| `/portal/*` | Customers | The Vue app. A guest is sent to `/login` and back |
| `/app` | Staff | Frappe Desk. Not changed by this app. Customers are refused |
| `/offer/<campaign>`, `/offer/<campaign>/*` | Guests | The only public route for offers and promotions: the Campaign's offer page (spec 024), then the step-by-step flow: questions, measuring, price and sign-up (specs 025 to 029). The old `/promo` and `/start/*` redirect here |
| `/quote/<name>?key=<key>` | Guests | A quote from its email link (spec 035): view it, tick extras, accept it and pay a deposit. The key is Frappe's Document Share Key |
| `/refer/<code>` | Guests | A friend's referral link (spec 010): redirects to the referral offer `/offer/<campaign>?ref=<code>` (spec 032) |

Business facts: ZAR, about 17 recurring customers, weekly maintenance billed monthly in advance, not VAT-registered. Customers are `Website User` accounts with the `Customer` role.

## Where things are

| Thing | Value |
| :--- | :--- |
| Bench | `~/frappe-bench` (plain bench, no Docker in dev) |
| Dev site | `evergro.local` (v15 only for now) |
| Repo | GitHub `evergro/evergro-portal` |
| Frappe app / module | `portal` / `Evergro`. This app keeps the name `portal` without the `evergro_` prefix (spec 014) |
| Frontend | `apps/portal/frontend/`, Vue 3, Vite, Tailwind 3 and `frappe-ui`. Build output goes to `portal/public/portal`, which git ignores. `bench build` builds it, like CRM: the top-level `package.json` has `postinstall` (`npm ci` in `frontend/`) and `build` scripts, which bench runs on `get-app`, `setup requirements --node` and `build` |
| API | `portal.api.portal` (customers), `portal.api.promo` (guests) |
| Specs | `specs/`. Every doctype and custom field is listed in `specs/data-model.md` |
| Docs | `docs/`, written by the rules in `DOCS.md` |

## Rules for this app

- Do exactly the phase you were asked for, then stop. Do not create screens, routes, APIs or doctypes that the current phase does not name.
- The UI is the Figma Make mockup ported to Vue. Keep its look. Change only where its data comes from, unless a phase says otherwise.
- Data comes from `portal.api.portal` through `createResource` from `frappe-ui`, in composables under `src/data/`. Views never call `fetch` or import `mockApi`.
- Use a `frappe-ui` component when we have no component for the job, or when its component does more than ours, fits the Evergro theme and makes the responsive layout easier. Otherwise keep the mockup component.
- The API returns the exact shape of `src/types/index.ts`. The types are the contract.
- The customer comes from the session, never from the client. Every `name` or `id` argument is checked for ownership (spec 003).
- Customers use `/portal`. Staff use `/app`. Guests see `/`, `/login`, `/offer/*`, `/quote/<name>?key=<key>` and `/refer/<code>`.
- Never return, log or fetch with `get_all` the card `authorization_code`. It is a Password field.
- Use standard doctypes first. A new doctype or custom field is allowed only when `specs/data-model.md` lists it with the reason no standard one works.
- Fixtures hold custom fields. Doctypes live in the app. Patches are safe to run twice.
- Run `python3 scripts/generate_tree.py --write` after you add or remove files, so the tree in `ARCHITECTURE.md` stays current.
- Ask when a spec is unclear. Do not guess.

## Frappe v16 (spec 056 in `portal`)

We are moving every custom app from Frappe 15 to 16 (master spec: `portal/specs/056-frappe-v16-migration.md`). Until the cutover, write code that works on both. After it, v16 only. Dev is `evergro.local` (v15); the v16 test site is `evergro-v16.local` once its Phase 2 is done.

- Tests extend `IntegrationTestCase` (they create or save documents) or `UnitTestCase` (in-memory only). Never `FrappeTestCase`. Use `frappe.in_test`, not `frappe.flags.in_test`.
- Give every `get_all`, `get_list`, `get_value` and `get_values` call whose result depends on order an explicit `order_by`. v16 sorts by `creation`, v15 by `modified`, so the default changes silently. Add a test that fails if the order flips.
- Never call `frappe.db.commit()` in a document hook or in anything a hook calls. `frappe.sendmail(now=True)` no longer commits.
- A `has_permission` hook returns `True` or `False`, never `None` or another value.
- Prefer `frappe.qb` or `get_all` with filters to raw SQL. Say in the commit message why a raw `frappe.db.sql` call is needed.
- Compare a Single doctype value as its real type (`== 1`, not `== "1"`).
- Whitelisted methods that change data accept `POST` only. Do not call `frappe.db.value_cache` or other cache internals.
- Never type a Desk URL. Desk is `/app` on v15 and `/desk` on v16; build it in one helper.
- No new classic print format and no wkhtmltopdf features. PDFs render with Chromium on v16.
- Declare any library the app imports (for example `bleach`) in the app's own dependencies. Do not rely on Frappe's.
- Dependency pins: `frappe >=15.0.0,<17.0.0` until the cutover phase. Raise the floor only there.
- Do not use an API the Frappe "Migrating to version 16" wiki lists as removed or deprecated. If you must, say so in the spec.
- The portal's `/app` mentions in this file and in `docs/` stay until the cutover phase, then become `/desk`. Portal routes (`/portal`, `/offer`, `/quote`, `/refer`) do not change.

## Related apps

- `frappe_paystack`: payment pages, saved cards, charging a saved card. The portal and it share the site config key `google_maps_api_key`. Its `/promo/summer-special` page should later redirect to the matching `/offer/<campaign>` (spec 029; not changed from this repo).
- `evergro_core` (planned): brand tokens. The quote link page moved to the portal (owner, 2026-12-01; spec 035).
- `evergro_field` (planned): the crew app. It writes `Service Visit` records.

## Commands

| Task | Command |
| :--- | :--- |
| Frontend dev server | `npm run dev` in `frontend/` (port 8080, proxies to 8000) |
| Build the frontend | `bench build --app portal`, or `npm run build` in `frontend/` |
| Type check | `npm run typecheck` in `frontend/` |
| Lint | `ruff check .` and `ruff format --check .` |
| Frontend unit tests | `npm test` in `frontend/` |
| End-to-end tests | `npm run test:e2e` in `frontend/` (set the `E2E_*` variables, see spec 001) |
| Backend tests | `bench --site evergro.local run-tests --app portal` |
| After any hook or route change | `bench --site evergro.local clear-cache && bench --site evergro.local clear-website-cache` |
