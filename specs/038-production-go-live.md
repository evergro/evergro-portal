# Production go-live of the built portal work

Date: 2026-12-02
Status: **Blocked** on the owner: every phase is a deploy, a production data change or a Google Cloud step, which only the owner does or approves (global rules: production is read only for agents). Agents prepare exact commands and checks.

## Problem

Much of the portal is built only on dev. Production (read 2026-12-02) has none of the spec 019, 021, 023, 024 or 025 fields or records: no pin or drawing fields on Address, no Route Zone, no Campaign pages, no offer items, packages or Subscription Plans. Several production records would also give wrong prices the day the offer flow goes live. Owner steps from many specs' Progress notes are scattered.

## Goal

One ordered checklist takes production from today to the portal working for real customers: deployed, migrated, the data right, the settings set, Google working, zones drawn, a pilot invited, each step checked.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | One list | This spec is the list. Other specs' "after deploy" notes point here |
| 2 | Data fixes are proposals | Each production change is written as an exact Desk step or a `bench --site erp.landscapers.evergro.co.za execute …` command, with a read-back check, for the owner to approve |
| 3 | Record names (spec 022) | No rename on production. The owner decided on 2026-12-01 that built and standard ERPNext names stay and only new records take the new names (roadmap, owner decisions on the business notes). If the owner later wants renames, Phase 6 holds the plan |
| 4 | Order | Deploy, then data, then settings and Google, then zones, then the pilot. A step that needs an earlier one says so |

## Doctypes

| Doctype | Standard or ours | What it does here | New field or record, and why |
| :--- | :--- | :--- | :--- |
| `Item`, `Item Price`, `Item Group` | Standard | Fixed before the offer goes live (Phase 2) | None |
| `Evergro Portal Settings`, `Company` | Ours, standard | Set (Phase 3) | None |
| `Route Zone`, `Employee Group` | Ours, standard | Drawn and set (Phase 4) | None |
| `User`, `Portal User` | Standard | The pilot (Phase 5) | None |
| `Customer`, `CRM Lead`, `Lead`, `Address` | Standard | Renames, only if the owner asks (Phase 6) | None |

## Data

No code. Production changes only, each approved.

## Phases

### Phase 0: what is built and not live

- List portal commits on local `main` and on `feat/025-offer-packages-and-questions` that production lacks (production image was built from GitHub `9c69b8e`), and the patches each brings. Read production again for the facts below.
- Facts read on 2026-12-02 (read only): Address has only `custom_access_notes`, `image`, `custom_contact_html`, `custom_property_contact` (the last two not from the portal); no Route Zone doctype; no Campaign; no `SVC-*` or `PKG-*` items, no Product Bundle; Company phone and WhatsApp are set; `google_maps_api_key` is set; 0 Employee Groups, 7 active Employees; 0 Service Visits; 3 users with the Customer role; CRM Lead has a custom field `custom_address` not made by the portal.

### Phase 1: deploy (owner)

- The owner pushes `main` (with spec 025 to 029 merged, owner's condition) and deploys as `~/.claude/CLAUDE.md` says. The migrate runs the seeds: offer items, packages, slice Item Prices (only where missing), Campaigns **Standard prices** and **Spring special**, the Desk logo, and the later specs' plans and statuses.
- Check: the `create-site` log has no error; the Error Log has nothing new; Address shows the **Lawn and property** section; `/offer/standard` opens.

### Phase 2: prices that would be wrong on day one (owner approves each)

| Record on production | Problem | Proposal |
| :--- | :--- | :--- |
| `SRV-CLEANUP` Item Price, Standard Selling, **R1.00** per Job (valid from 30 Mar) | The offer would sell the clean-up for R1, and the seed does not add R650 because a price exists | End it (Valid Upto yesterday) and add R650 per Job from today (the `Legacy 600` list and spec 025 use R650) |
| `SRV-PAVE-WEED-ADDON` Item Price, Standard Selling, **R0.58 per Square Meter**; its Subscription Plan **Standard Weed Control Add On** costs R60 a month; the item's stock UOM is Month | The offer reads the add-on price per month (spec 028 Decision 3 picks the stock UOM): with no Month price it would show "We confirm the price" | Add R60 per Month from today; keep or end the per m² price as the owner prefers |
| `SRV-POOP-SCOOP-ADDON`, `SRV-POOL-SKIM-ADDON`, `SRV-BUNDLE-POOP-POOL-ADDON`, `SRV-PAVE-WEED-ADDON`, `SRV-CLEANUP` | Item groups Maintenance Services and Once-Off Services; the offer lists add-ons from **Offer Add-ons**, and the referral discount (spec 032) treats Maintenance Services as the standard visit | Move them to **Offer Add-ons** (spec 025 production step). `SRV-PAVE-WEED` (once-off, per m²) to Once-Off Services |
| `SRV-MAINT-WEEKLY` has two Standard Selling prices of R237.50, one per Month and one per Visit | Confusing for staff; the reader picks the stock UOM (Visit) | Owner: end the per Month one |
| The monthly add-ons' stock unit (spec 028 decisions #60): an add-on is priced a month only when its **Default Unit of Measure** is **Month**; any other unit reads as a once-off price. The seed moves only items never sold | Production's poop scoop, pool skim and the bundle may be in Nos with sales: they would show once-off | Check each add-on's unit and its Standard Selling price unit; set Month (UOM Month exists on production) |
| The slice prices (R0.80, R0.55, R0.40, R0.30 lawn, R0.10 paving, R0.55 beds, R1.20 hedge, GreenCare R180, R330, R540) | Seeded from the business notes; production's weekly plans charge R200 to R300 a visit today | Owner checks a few real lawns against them before the offer is published |

- Check: read each record back; open `/offer/standard` and see the add-ons with the right prices.

### Phase 3: settings and Google (owner)

- **Evergro Portal Settings**: Quote follow-up agent (Gomolemo Msayi's user, found 2026-12-01), Standard visit item group **Maintenance Services** (after Phase 2), minimums R100 a visit, weekly and fortnightly (owner, 2026-12-03, spec 041; production holds whatever staff set, so set both on go-live).
- **Company**: Default target rate per man-hour (no value yet).
- **Google Cloud**: enable billing on the key's project; allow Maps JavaScript, Places API (New), Geocoding, Street View Static and Maps Static; allow `https://erp.landscapers.evergro.co.za/*` (and server calls for the photo job, spec 023). Then run `bench --site erp.landscapers.evergro.co.za execute portal.patches.queue_front_images.execute` (about 50 calls).
- **Google rating** (spec 039, 041): set **Company** > **Google place ID** to `ChIJOUIX2d5dbqYR9UdPT9uukIo` (Evergro Landscapers, 66 HF Verwoerd St, Heidelberg; found on 2026-12-03 with a Places (New) text search), then run `bench --site erp.landscapers.evergro.co.za execute portal.services.google_rating.refresh`. The site's key already answers Places on dev.
- Email Template **Portal Invite**: add the gradient (order item 17c). Gmail dark-mode check with a real send to a staff address (spec 024 Progress, 17c).
- Check: the setup guide (spec 031) shows steps 2, 3, 5 to 7 and 9 ticked.

### Phase 4: zones, pins and crews (owner and office)

- Draw the Route Zones (setup guide step 1), make an Employee Group per crew, place the pin and drawing of each subscriber's property (spec 034's "no pin" list), tick **Verified by staff** after checking, and tick **Create service visits** on each subscription when its zone is right.
- Check: **Properties by zone** shows every subscriber in a zone; Schedule shows visits for a pilot customer.

### Phase 5: the pilot (owner names it, spec 017)

- The owner names 3 to 5 pilot customers; staff invite them (spec 017 runbook). Read the rendered invite on production before the queue sends it (owner's rule).
- Check: the pilot logs in, sees visits, saves a card.

### Phase 6: renames (only if the owner asks)

- Not planned (Decision 3). If asked: a patch per doctype with `frappe.rename_doc`, run after a backup, Customers first (links follow), never Paystack records, one doctype per deploy, with a list of old and new names for the owner first.

### Phase 7: other apps' steps that touch the portal

- `frappe_paystack`: `/promo/summer-special` should redirect to `/offer/standard` (their change).
- Wiki and Raven go with the deploy that carries the `/apps` fix (`3c39799`, order item notes).

## Tests

No code. Each phase has its read-back check.

## Out of scope

Deploys of `frappe_paystack` and `freepbx` beyond what the portal needs; the books (order 10b).

## Open questions

1. Phase 2 proposals, one by one (owner).
2. Pilot names (owner, spec 017 question 1).
3. Plan and add-on names on production (spec 040, 2026-12-03): the add-on Items are named like "Weekly Dog Poop Scoop - Monthly Add-On", and the Subscription Plans the portal seeds take the Item's name ("…, paid yearly" for the yearly twin). The portal now shows the customer "Weekly Dog Poop Scoop" and "Standard package" with how often beside it, so no rename is needed for the screens. Nothing on production is renamed by code. If the owner wants cleaner names in Desk and on invoices too, rename the Items' `item_name` by hand (the plan names are their document names and are linked from subscriptions; leave them).

## Progress

- 2026-12-02: Spec written from the production read of 2026-12-02 and the owner steps in specs 017, 019, 020, 022, 023, 024 and 025.
- 2026-12-04: Phase 1 done. Production deployed about 11:30 SAST from GitHub portal `main` `3fe9dd8`, frappe_paystack `version-15` `eca692a`, freepbx `main` `00112d9`, and the new apps Wiki (`version-3`) and Raven (`main`). Backups before: `20261204_062345` and `20261204_110225`. The first migrate failed (site down about 25 minutes) because the five add-on items (`SRV-CLEANUP`, `SRV-POOP-SCOOP-ADDON`, `SRV-POOL-SKIM-ADDON`, `SRV-BUNDLE-POOP-POOL-ADDON`, `SRV-PAVE-WEED-ADDON`) sat in Maintenance Services and Once-Off Services; with the owner's approval they were moved to Offer Add-ons with their income accounts kept on the item (clean-up 4112; the four monthly add-ons already had 4120 Weed Control Revenue, which looks wrong for poop scoop and pool skim). The same fix is code on local `main` `1ec29af`, not yet on GitHub: the owner pushes it. Compose: restart `unless-stopped`, log rotation 20 MB x 5, network subnet pinned to 172.19.0.0/16, `APPS` includes `wiki raven`; old files kept as `docker-compose.yml.bak-20261204` and `frappe_docker/apps.json.bak-20261204`. `/wiki` gives 404 until a Wiki Space exists. Phases 2 to 5 are open; the full owner checklist from a production read after the deploy (items, prices, settings, templates, terms, readiness counts, rollout steps and decisions) is in `~/frappe-bench/.claude/production-rollout-2026-12-04.md`, outside the repo because it holds production specifics.
