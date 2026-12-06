# Walk-through with time passing: Gomolemo and a referred friend, March to November 2026

Date: 2026-12-06
Status: **Dropped** (2026-12-06). The owner tested the system by hand and is happy with it. The wipe script was deleted by the owner's order: nothing is wiped, and no code in this repo deletes test data. The backup of `evergro.local` taken before the partial wipe is kept (see Progress).

## Problem

Spec 040 walked each screen once. Nobody has followed one customer through a whole year of the system: offer, accept, the R1 card check, the first visit, the crew's actions, the charge, the notifications, a referral, a cancellation and a win-back. Dev is also cluttered with test data of earlier specs, so any result is hard to trust.

## Goal

A clean dev site and one customer, Gomolemo (`GM2423HF`, login `gomolemomsayi@gmail.com`, a staff member acting as a test customer), who goes through the real code paths with the clock moved on. The friend `ntandomazibuko@gmail.com` is the referred prospect. Everything the owner can see (portal, Desk, notifications, schedule, invoices) is checked on the way, and every fault is fixed (small) or listed (big).

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where | `evergro.local` only. Never production. Email stays muted, the scheduler stays off |
| 2 | Paystack | Mocked: the browser's inline script is faked as in spec 040, and verify, charge and webhook are made by calling the same service functions in process with a fake Paystack answer. No real call |
| 3 | Time | The scheduler is off. Time moves with `freezegun` around in-process calls of the scheduled job functions (`create_visits`, the billing job, the reminders) and the crew actions. Documents made while the clock is moved carry that date in their own date fields; `creation` stays real |
| 4 | Test data | Everything clearly test data is deleted by a one-time script (`wipe.py`, deleted 2026-12-06), which is allowed to delete visits and invoices on dev because the app never does. Kept: all masters, real-looking zones (Katlehong, Magagula Heights), Campaigns, and `NM0432GE` (Ncedo Mazibuko, not named in the request, not clearly test data) |
| 5 | Gomolemo | Recreated clean: a new Customer through the offer sign-up (the real path), a Website User with the Customer role, a saved test card from the R1 card check. All his notification switches on |
| 6 | The friend | `ntandomazibuko@gmail.com` stays a prospect (a Lead and an Address from the offer, no Customer) until part 2 makes him sign up with Gomolemo's referral link |
| 7 | Collection hour | The owner expects 05:00 on the service day. The code collects at noon (`COLLECTION_HOUR = 12`, `frappe_paystack` `utils/subscription.py`, cron `0 12 * * *` in its `hooks.py`). Reported, not changed |
| 8 | Fixes | Small bugs: a `fix/057-<what>` branch off `main` with a test that fails first, merged into this branch. Bigger ones are listed in Progress |
| 9 | Evidence | A screenshot per step in `~/frappe-bench/.claude/walkthrough/2026-12-06/` (outside the repo), at 414 and 1280 px |

## Doctypes

None added. Every doctype the journey touches is read or written through the app's own code.

## Data

Helper code only: none: the walk-through helpers were dropped. No field, no patch.

## Phases

### Phase 0: spec and backup

- Build: this spec; `bench --site evergro.local backup --with-files`.
- Check automatically: the four backup files exist and are not empty.
- Check by hand: none.

### Phase 1: the wipe

- Build: `wipe.py` lists each class and count in `~/frappe-bench/.claude/walkthrough/2026-12-06/wipe.md` before it deletes. Submitted documents are cancelled, then deleted; ledger rows, comments, versions, files, ToDos, notification logs, share keys, Paystack logs go with them. The Tuesday Route Zone, the Campaign and the Items the offer needs are checked.
- Check automatically: after the run no customer, invoice, payment, visit, subscription or user of a test class is left; masters are unchanged (counts before and after in the notes).
- Check by hand: Desk lists look clean.

### Phase 2: the first journey (part 1 ends here)

Offer with Gomolemo's details, accept, R1 card check, subscription and first visit, the service day (arrived, completed with before and after photos, the plan's tasks, notes and Team note, done), the notifications and the Schedule, the charge, the schedule update. Checklist in Progress.

### Phase 3 (part 2, not started)

Referral by the friend, one month active, cancellation, a month later a win-back, month by month from 1 March to November 2026, then every other thing the system can do (skip, reschedule, declined card, late fee, dunning, billing day change, birthday month, member offers, quote link, waitlist, zone move, pause, card expiry).

## Tests

- Unit: each bug fix has a test that fails without the fix.
- The wipe is checked by counts, not by a unit test (it runs once).
- Playwright: the customer journey is driven in the browser by `agent-browser` or Playwright and screenshots are read.

## Out of scope

Production, new features, design changes (owner's list).

## Open questions

1. Collect at 05:00 or at noon? The owner wrote 05:00; the code and its tests say noon. Not changed (Decision 7).
2. Ncedo Mazibuko (`NM0432GE`) is kept; delete it too?

## Progress

- 2026-12-06: Spec written from spec 040 and the owner's request. Backup before anything was touched: `sites/evergro.local/private/backups/20261206_143757-evergro_local-database.sql.gz` (12.6 MiB), `...-files.tar` (12.0 MiB), `...-private-files.tar` (8.7 MiB), `...-site_config_backup.json`.

- 2026-12-06: Dropped by the owner. `wipe.py` and its package were deleted from the repo. Do not recreate a wipe script.
