# Frappe v16 migration (all custom apps)

Date: 2026-12-06
Status: **Draft.** Waits for the owner to answer the open questions and to start Phase 0. This is the master spec for `portal`, `frappe_paystack` and `freepbx`. The two other repos hold a short spec each (`frappe_paystack` 011, `freepbx` 014) that lists only their own work and points here.

## Problem

Production and dev run Frappe 15. We build every new feature on v15 while v16 is the current Frappe release line, and the longer we wait the more code we must port. Our code also leans on behaviour v16 changes without an error: the default sort of `get_all`, `get_list` and `get_value` moves from `modified` to `creation`.

## Goal

All three apps and every third-party app we run work on the Frappe v16 release the owner picks (the owner wrote "v16.60", the roadmap says "v16.6"; see question 1), dev and production both run it, and the apps' rules files tell every agent how to write v16 code. Nothing a customer or the office uses changes: the same pay links, quotes, calls, reminders and portal screens work, with the same numbers.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where v16 runs first | A second bench `~/frappe-bench-v16` with site `evergro-v16.local`, restored from a dev backup. `evergro.local` stays on v15 until Phase 9, so feature work does not stop |
| 2 | How code is ported | In two steps. Phase 1 makes the code v16 safe while still running on v15 (works on both). Phases 3 to 6 fix what only v16 shows. Each step ships to v15 production on its own |
| 3 | Dependency pins | Widen to `frappe >=15.0.0,<17.0.0` (and `erpnext` the same) in Phase 1. Raise the floor to 16 only in Phase 9, so production can still deploy from `main` and `version-15` until the cutover |
| 4 | Branches | Each app keeps its base branch (`main`, `version-15`) until the cutover. `frappe_paystack` then gets a `version-16` branch (the image build clones that branch name). Portal and freepbx stay on `main` |
| 5 | Test base class | `IntegrationTestCase` for tests that create or save documents, `UnitTestCase` for in-memory logic. Not `FrappeTestCase` (removed in v17) |
| 6 | Sort order | Every `get_all`, `get_list`, `get_value` and `get_values` call whose result depends on order passes `order_by` explicitly. No call relies on the default |
| 7 | Third-party apps | Each is checked in Phase 0 and gets one of: use its v16 branch, pin and carry a patch, or leave off. Raven AI and the CRM fork are not carried over |
| 8 | Production | Rehearsed on a restored backup first. The cutover is the owner's, with a backup and the v15 image kept for rollback. Never started by an agent |
| 9 | Rules files | Updated in the same change as this spec (see "Rule changes") so agents write v16 safe code from today |

## Doctypes

No new doctype or custom field. The migration changes existing ones only where v16 forces it (a patch listed in Phase 3).

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| Workspace (`Evergro`, `Calls`, `Paystack Dashboard`) | Ours, standard doctype | v16 resets customised standard workspaces on migrate and adds the Workspace Sidebar | None. Export before and compare after |
| Print Format (3 Paystack formats) | Ours, standard doctype | Classic print formats are deprecated in v16 and stop working in v17 | None. Convert in Phase 5 |
| Page `Paystack Reconciliation` | Ours | Page JS loads as an IIFE in v16, so globals stop leaking | None |

## Data

No new fields, settings or records. Patches stay safe to run twice. Any patch Phase 3 adds is listed in the app's `patches.txt` and in its `specs/data-model.md` only if it changes a field.

## What v16 changes for us

Source: the Frappe and ERPNext "Migrating to version 16" wiki pages. The counts come from a search of the three apps on 2026-12-06 (the portal's counts exclude nothing; tests are included). They size the work and are re-counted in Phase 0.

| v16 change | What it does to us | portal | frappe_paystack | freepbx |
| :--- | :--- | :--- | :--- | :--- |
| Default sort is `creation`, not `modified` (`get_all`, `get_list`, `get_value(s)`, `qb.get_query`) | Silent change of "latest" and list order | 238 list calls, 385 value calls | 154, 478 | 43, 69 |
| `get_all` and `get_list` run on the query builder; SQL function syntax changed | Possible errors or different rows | 16 raw `db.sql` | 1 | 3 |
| `FrappeTestCase` deprecated (removed in v17) | Tests must move | 205 | 2 | 69 |
| `frappe.flags.in_test` deprecated, use `frappe.in_test` | Search and replace | 6 | 3 | 0 |
| `frappe.db.commit()` not allowed in document hooks | Check each is not reached from a hook | 49 | 91 | 8 |
| `sendmail(now=True)` no longer commits | Commit by hand if needed | 0 | 1 | 0 |
| `has_permission` hooks must return `True` explicitly | A hook that returns a truthy value or `None` now denies | 0 | 0 | 2 |
| `db.get_value` on a Single returns typed values | `== "1"` is now `== 1` | check | check | check |
| `bleach` replaced by `nh3` in `sanitize_html` | We must declare `bleach` ourselves if we use it | 3 | 0 | 0 |
| Hard-coded `/app` Desk links (Desk is now `/desk`) | Links break or redirect | 4 | 5 | 0 |
| `override_doctype_class` must inherit the class it overrides | `EvergroSubscription` | check | none | none |
| Classic print formats deprecated | 3 Paystack formats | 0 | 3 | 0 |
| Print formats and email PDFs render with Chromium, not wkhtmltopdf | New dependency on the server and in the image | check | check | check |
| Report, Dashboard Chart and Page JS load as IIFEs | Globals stop leaking | 3 reports | 5 reports, 1 page | 3 reports |
| Customised standard workspaces are reset on migrate | Our 3 workspaces | 1 | 1 | 1 |
| Whitelisted `logout`, `web_logout`, `upload_file`, `send_login_link` need POST | Portal login and uploads | check | none | none |
| Python 3.14+ and Node 24+ | Already met on dev (3.14.2, 24.22) and production (3.14) | met | met | met |
| MariaDB and Redis minimums | Not stated on the official pages. Third-party guides say MariaDB 11.8 | check | check | check |

The ERPNext changes (party bank account and pricing rule whitelisted methods, timesheet billing, German ledger, Item Wise Tax Detail child table, Tax Withholding Entry) do not touch the code we wrote. Phase 3 checks that nothing of ours reads the old `item_wise_tax_detail` JSON field.

## Phases

Phase 0 and 1 run on v15 and are safe to ship on their own. From Phase 2 the work happens on `evergro-v16.local`.

### Phase 0: baseline and inventory (v15)

- Build: a table in this spec's Progress of (a) every installed app, its version and its v16 branch, release or support statement; (b) the MariaDB, Redis and Chromium needs of the chosen v16 release; (c) the `frappe_paystack` modules that fail on dev since the 2026-11-30 upgrade, triaged into "fix now" or "known"; (d) the CRM fork switch finished (freepbx 011), so dev runs upstream CRM like production; (e) a fresh count of every row in the table above.
- Check automatically: `bench --site test-<app>.local run-tests --app <app>` for each app; the failing list is written down, not fixed blindly.
- Check by hand: owner reads the app table and answers questions 1 to 4.

### Phase 1: v16 safe code on v15 (tracer bullet, one app at a time)

- Build, per app, in this order: pins widened to `>=15.0.0,<17.0.0`; tests moved to `IntegrationTestCase` or `UnitTestCase` (confirm the import works on 15.128; if not, a one line shim in the app's test helper, not in each test); `flags.in_test` to `frappe.in_test`; explicit `order_by` on each call that depends on order, with a test per call that fails when the order flips; `has_permission` hooks return `True` or `False`; `bleach` declared; Desk links built from one helper, not typed as `/app/...`; each `frappe.db.commit()` reviewed and removed or kept with the reason in the commit message.
- Check automatically: the app's full backend suite passes on `test-<app>.local` (v15) before and after; `ruff check` and `ruff format --check`; a new test for each changed `order_by` and each permission hook.
- Check by hand: on `evergro.local`, open the Customer list, a Sales Invoice with a pay link, the Calls tab and the portal Home, and see the same data in the same order as before.

### Phase 2: the v16 bench

- Build: `~/frappe-bench-v16` with `frappe` and `erpnext` on `version-16`, Python 3.14, Node 24, our three apps linked to the Phase 1 branches, and the third-party apps from Phase 0. Site `evergro-v16.local` restored from a dev backup, then `bench migrate`. `bench setup-chrome` for PDFs. A script `~/frappe-bench/.claude/make-v16-bench.sh` repeats it. The owner runs anything that needs the MariaDB root password.
- Check automatically: `bench --site evergro-v16.local migrate` finishes with no traceback; `bench doctor`; the site opens at `/desk` and `/portal`.
- Check by hand: log in as Administrator and as a test customer; the Customer list and a Sales Invoice show the same records as dev.

### Phase 3: make the suites green on v16

- Build: fix what migrate and the tests show, in this order: patches that fail, controllers and hooks, query builder and raw SQL (`frappe.db.sql` calls), typed Single values, `item_wise_tax_detail` readers, `override_doctype_class`, POST only methods used by the portal. One commit per fix with its cause.
- Check automatically: every app's backend suite passes on `evergro-v16.local` copies named `test-<app>-v16.local`; a patch that fails twice is not "fixed" until it runs twice cleanly.
- Check by hand: the test counts in this spec's Progress equal the v15 counts.

### Phase 4: Desk screens

- Build: compare the three workspaces, the Reconciliation page, the 11 report scripts and every `doctype_js` file (softphone card, navbar icon, Paystack buttons, Calls tab) against v15 with screenshots; fix IIFE and global leaks; set the add-to-apps-screen hook; check the CRM `/crm` softphone still loads.
- Check automatically: a Playwright pass that opens each workspace, report and page and fails on a console error.
- Check by hand: owner opens each Desk screen listed in the apps' `docs/` on v16 and compares with the v15 screenshots in `docs/`.

### Phase 5: print and PDF

- Build: convert the three Paystack print formats off the classic builder; check the invoice, receipt and refund PDFs and the invoice email attachment render with Chromium; check the portal quote PDF and the Paystack receipt.
- Check automatically: a test that renders each print format to PDF and checks the page count and the invoice number text.
- Check by hand: owner compares one printed invoice from v15 and v16 side by side.

### Phase 6: portal and field flows

- Build: run the portal frontend against v16 (`frappe-ui` 1.2, Vite 8): login, Home, Schedule, Support, Account, quote link, offer flow, referral link, installable app and push. Change `/app` in docs and copy to `/desk` only in Phase 9 (v15 uses `/app`).
- Check automatically: the portal Playwright suite and the frontend unit tests pass on `evergro-v16.local`.
- Check by hand: the portal on an iPhone, as a customer, through the quote link and the payment step.

### Phase 7: hand checks that need the real world

- Build: nothing new. Run the checks in `specs/` that name a real outside system, on the v16 site with test settings, never on production data that sends money or messages: one outside call through the PBX (freepbx 009), one Paystack test charge and webhook (frappe_paystack 004 and 005), one reminder email, one WhatsApp template send if `frappe_whatsapp` stays.
- Check automatically: the reconciliation job books the test payment once.
- Check by hand: the owner confirms each one on screen.

### Phase 8: production rehearsal

- Build: restore the latest production backup to `rehearsal.local` on the v16 bench, migrate it, time it, and run every suite and Phase 7 check against the real data. Write the exact cutover commands in `docs/guides/v16-cutover.md` of each app that changes (portal holds the shared one), including the image build, the rollback and the time the site is down.
- Check automatically: migrate on the production copy finishes with no traceback; row counts of Customer, Sales Invoice, Payment Entry, Subscription and Paystack logs match the backup.
- Check by hand: the owner opens ten known customers and compares balances with production.

### Phase 9: cutover (owner only)

- Build: the owner approves the date. Raise the pins to the v16 floor, create `frappe_paystack` `version-16`, update `frappe_docker/apps.json` and the build args, push, build `evergro:v16-latest`, take a backup, run `docker compose down` and `up -d`, watch `create-site`. Change the Desk links and docs from `/app` to `/desk`. Switch dev (`evergro.local`) to v16 and archive the v15 bench.
- Check automatically: `create-site` logs show a clean migrate; the health checks and the portal login return 200.
- Check by hand: the Phase 7 list on production, with the owner's own card and phone, then watch the next scheduled jobs (the reminders and collection jobs) the next day.

### Phase 10: clean up

- Build: delete the v15 shims, the temporary `order_by` tests that only guarded the move, and the v15 notes in the apps' `AGENTS.md`; update `ARCHITECTURE.md`, `docs/` and screenshots; rewrite the rules from "write v16 safe code" to "write v16 code".
- Check automatically: full suites green; `ruff` clean.
- Check by hand: owner reads the new `AGENTS.md` once.

## Rule changes

Applied by this spec to each app's `AGENTS.md` (`CLAUDE.md` imports it) and to `~/.claude/CLAUDE.md`. They are in force from today and describe code that works on v15 and v16.

- Tests use `IntegrationTestCase` or `UnitTestCase`, never `FrappeTestCase`, and use `frappe.in_test`.
- Every list or value call whose result depends on order passes `order_by`. Never rely on the default sort.
- No `frappe.db.commit()` in a document hook or anything a hook calls.
- A `has_permission` hook returns `True` or `False`.
- Do not hard-code `/app` or `/desk`; use the one Desk URL helper.
- Prefer `frappe.qb` or `frappe.get_all` with filters over raw SQL; every raw SQL call is a reason in the commit message.
- Whitelisted methods that change data use `methods=["POST"]`.
- No `wkhtmltopdf` features in print formats and no new classic print format; use the print format builder.
- A Single doctype value is compared as its real type.
- Widen the dependency pins to `<17.0.0`; raise the floor only in the cutover phase.
- Test on `evergro.local` (v15) and, once Phase 2 is done, `evergro-v16.local`.

## Tests

- Unit: each changed `order_by` and each permission hook has a test that fails if reverted (revert, see it fail, restore).
- Backend: every app's full suite on v15 (before and after Phase 1) and on v16 (Phase 3).
- Playwright: Desk screens (Phase 4), portal flows (Phase 6).
- Migration: migrate runs twice on the rehearsal copy and the second run changes nothing (Phase 8).

## Out of scope

- New features during the migration. A feature spec that is already in progress finishes on v15 first.
- Moving to v17 or removing deprecated v16 APIs we do not use.
- Raven, Wiki, Flow and AI features (roadmap). Each waits until the migration is done.
- Changing hosting, the database engine choice or the PBX.
- Rebuilding the portal's design or the Desk look.

## Open questions

1. Which v16 release? The owner wrote "v16.60"; the roadmap says "v16.6". Phase 0 reads the real release list and the owner picks one. Assumed: the newest stable v16 release the day Phase 2 starts, pinned by tag.
2. Production Docker: is the old v16 stack (`frappe-*` containers without `-v15`) to be reused or retired? It decides where the rehearsal runs. Assumed: the rehearsal runs on the dev server, not production.
3. Which third-party apps stay on v16: `frappe_whatsapp`, `raven`, `wiki`, `hrms` (production only), `print_designer`? Assumed: `payments`, `print_designer` and `wiki` stay, `raven` and the CRM fork do not.
4. When is the cutover window? Assumed: a weekend morning outside the reminder and charge jobs, announced to customers.
5. Do feature builds pause during Phases 2 to 8? Assumed: no, they continue on v15 under the new rules and are merged into the v16 branches as they land.

## Progress

- 2026-12-06: Spec written, with the rule changes applied to the three apps' `AGENTS.md` and `~/.claude/CLAUDE.md`. Sizing is a 3 to 4 week effort in total (about 12 to 18 working days). Nothing has been run.
