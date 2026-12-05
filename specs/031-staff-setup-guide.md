# Staff setup guide

Date: 2026-12-02
Status: **Done** (2026-12-02, Phases 0 to 2).

## Problem

A new site, or a new staff member, has no way to know what must be set before the offer flow, prices, visits and invites work: zones, prices, packages, campaigns, settings, the company's phone and WhatsApp, the Google key. The steps live in spec Progress notes and in `docs/guides`, and production is missing several of them today (see spec 038).

## Goal

A staff member opens the **Evergro** workspace in Desk and sees a setup guide like ERPNext's onboarding: Route Zones first, because they decide where we work, then everything else in order. Each step opens the right screen, says why it matters, and ticks itself when the data is really there.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Standard onboarding (owner) | Frappe's **Module Onboarding** with **Onboarding Step** records, shown by an onboarding block on a new public **Workspace** `Evergro` (module Evergro). All three are shipped as JSON in the app's module folders, so `bench migrate` installs them on every site. No custom page |
| 2 | Who sees it | Roles System Manager and Sales Manager (`allow_roles`). Customers never reach Desk |
| 3 | A step ticks itself from real data | Frappe ticks a step only when it is done through the guide. Ours tick from the data: `portal.services.setup_guide.refresh()` sets `is_complete` on each step whose check passes (and clears it when the data goes away), on `after_migrate`, daily, and from the doc events of the doctypes the steps watch. Each step's check is one small function in that module; nothing else decides it |
| 4 | Order (owner) | Zones first, then the rest in the order a site needs them (table below) |
| 5 | The Google key | It lives in the site config, which staff cannot set in Desk. The step explains it, shows whether a key is set (never the key) and links the Route Zone map, which fails visibly without it |
| 6 | Workspace content | The onboarding block on top, then shortcuts (Route Zone, Campaign, Evergro Portal Settings, Item Price filtered on Standard Selling, Service Visit, Subscription, Portal Rollout report, Waitlist by area report) and links to the staff guides in `/docs` (the Wiki) |

### The steps

| # | Step | Action | Ticks when | Why it matters (shown on the step) |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Draw your Route Zones | Create Entry `Route Zone` | An active zone with a boundary and a weekday | Zones decide where we work: an address outside every zone is put on the waitlist, and visits come on the zone's weekday |
| 2 | Check the map key | Go to Page `/app/route-zone` | `google_maps_api_key` is set in the site config | Every map, the offer flow and property photos need it. Ask your administrator to set it and to enable billing on the Google Cloud project |
| 3 | Add the company phone and WhatsApp | Go to Page `/app/company` | The default Company has **Phone No** and **WhatsApp number** | Customers see them on Support and on every offer page |
| 4 | Set the area prices | Go to Page `/app/item-price?price_list=Standard%20Selling` | Every slice item in **Area rates** has a valid Standard Selling price | The offer flow, quotes and plans are priced from these. A slice without a price turns the package into a quote by hand |
| 5 | Check the area rate limits and minimums | Update Settings `Evergro Portal Settings` | The slice table has rows and the weekly minimum is above 0 | The limits split a lawn into price slices; the minimum is the least a visit costs |
| 6 | Check the packages | Go to Page `/app/product-bundle` | Three Product Bundles whose parent items are in **Offer Packages** | The packages a visitor chooses from |
| 7 | Price the add-ons | Go to Page `/app/item?item_group=Offer%20Add-ons` | Every item in **Offer Add-ons** has a valid price in its stock UOM | An add-on without a price shows "We confirm the price" |
| 8 | Write your offer questions | Go to Page `/app/campaign` | A running New clients Campaign with questions | The conversation that recommends a package |
| 9 | Choose who follows up | Update Settings `Evergro Portal Settings` | **Quote follow-up agent** and **Standard visit item group** are set | Quotes, verifications, waitlists and referral discounts need a person and a group |
| 10 | Set the crew and the target rate | Go to Page `/app/employee-group` | An Employee Group is set on every active zone, and the Company has a **Default target rate per man-hour** | Visits are budgeted in hours from it; a visit cannot be made without it |
| 11 | Set customer defaults (spec 046) | Go to Page `/app/company` | The Company has payment terms and default selling terms, Residential has payment terms and a price list, Selling Settings a territory other than All Territories, Accounts Settings fetches payment terms, Standard Invoice Terms exist and the weed control rate is above 0 | New customers, quotes and invoices take their terms, price list and territory from these |
| 12 | Invite your customers | View Report `Portal Rollout` | At least one customer has a portal login | The portal is for them |

## Doctypes

| Doctype | Standard or ours | What it does here | New field or record, and why |
| :--- | :--- | :--- | :--- |
| `Workspace` | Standard | The **Evergro** workspace | New record (no Evergro workspace exists on dev or production) |
| `Module Onboarding` | Standard | **Evergro setup** | New record |
| `Onboarding Step` | Standard | The eleven steps | New records |
| `Route Zone`, `Evergro Portal Settings`, `Campaign`, `Company`, `Item`, `Item Price`, `Product Bundle`, `Employee Group`, `Portal User` | Standard and ours | What the checks read | None |

## Data

Workspace, Module Onboarding and Onboarding Step JSON under `portal/evergro/`. `portal/services/setup_guide.py`. Hooks: `after_migrate`, a daily event, `doc_events` on the watched doctypes calling `refresh`. No new field.

## Phases

### Phase 0: facts

- On `evergro.local` (v15): a Module Onboarding shipped in an app syncs on migrate and shows on a workspace's onboarding block; setting `is_complete` on a step from code shows ticked; `allow_roles` hides it from other roles. Production has twelve Module Onboardings (four complete) and no Evergro workspace (read 2026-12-02).

### Phase 1: the workspace and the first three steps (tracer bullet)

- Build: the workspace, the onboarding, steps 1 to 3 with their checks, `refresh` and its hooks.
- Check automatically: each check is false on an empty test site and true after the record is made; deleting the zone clears step 1; a Customer cannot read the workspace.
- Check by hand: open **Evergro** in Desk, follow step 1, draw a zone, come back and see it ticked.

### Phase 2: the other steps

- Build: steps 4 to 11 and their checks, the shortcuts.
- Check automatically: each check both ways; the guide is complete only when all are.
- Check by hand: walk the guide on `evergro.local`; screenshots `evergro-setup-guide-desk-light.webp`; a guide page `docs/guides/set-up-a-new-site.md` that follows the same order.

## Tests

`portal/tests/test_setup_guide.py`.

## Out of scope

- A wizard that fills data for staff, or a custom page.
- Steps for `frappe_paystack` and `freepbx` (their own apps; they can add their own Module Onboarding).

## Open questions

None.

## Progress

- 2026-12-02: Spec written from the owner's notes of 2026-12-02 (item 8).
- 2026-12-02: **Phase 0 done (facts on `evergro.local`, Frappe v15).** (1) `workspace`, `onboarding_step` and `module_onboarding` folders under a module are synced by `bench migrate` (`frappe/model/sync.py` IMPORTABLE_DOCTYPES); a file is imported again only when its `modified` is newer, and an import resets `is_complete` to the file's 0, so `refresh` runs `after_migrate`. (2) The workspace's onboarding block (`content` type `onboarding`) shows a Module Onboarding only when System Settings **Enable Onboarding** is on (it is on dev), the guide is not `is_complete`, and the user has one of `allow_roles` (System Manager is always added). (3) `check_completion` marks the whole guide complete for good once every step is complete or skipped, and hides it; `refresh` clears it again when a check fails. (4) The guide's buttons call `frappe.desk.desktop.update_onboarding_step`, which sets `is_complete` on a click: a **Go to Page** step is marked complete the moment it is opened, a Create Entry step after any save. That is why the method is overridden (decisions #90). (5) Workspace `roles` hide it from the sidebar (`is_permitted`); `get_desktop_page` itself checks only `public` and the module, and customers never reach Desk (spec 017). (6) Dev has 10 Module Onboardings (none complete) and no Evergro workspace; the Wiki spaces `docs` and `evergro` exist but hold no Wiki Page, so `/docs` answers 404. Production was not read (no SSH permission for this agent); the 2026-12-02 morning read is used.
- 2026-12-02: **Phase 1 done.** Workspace **Evergro** (public, module Evergro, roles System Manager and Sales Manager) with the onboarding block on top; Module Onboarding **Evergro setup** (allow Sales Manager; title "Set up Evergro") with steps 1 to 3: **Draw your Route Zones** (Create Entry Route Zone, full form), **Check the map key** (Go to Page `app/route-zone`, a callback message on what to ask the administrator), **Add the company phone and WhatsApp** (Go to Page `app/company`). `portal/services/setup_guide.py`: one check each (`has_route_zone`: an active zone with a weekday and a boundary of at least 3 points; `has_map_key`: only whether `google_maps_api_key` is set; `has_company_contacts`: the default Company's **Phone No** and **WhatsApp number**), `refresh` (sets and clears each step and the guide, writing only on a change), `update_onboarding_step` (the override: our steps are complete only when their check passes; skipping and other apps' steps go to Frappe). Hooks: `after_migrate`, daily, and `on_update`/`after_delete` of Route Zone and Company. Tests `test_setup_guide.py` (11 pass on `test-portal.local`): the guide is on the workspace with zones first; every step has a check; a customer does not get the workspace in the sidebar nor the guide's roles, a Sales Manager does; a zone ticks step 1 and deleting it clears it; an inactive or unbounded zone does not count; the key only checked for being set; the company needs both numbers; the guide is complete only when every step is; a click cannot tick a step without the data. On `evergro.local` after migrate all three steps tick (zones, key and numbers are set), so the guide is complete and hidden until Phase 2 adds steps that are not; the browser walk is done with Phase 2.
- 2026-12-02: **Phase 2 done.** Steps 4 to 11 as the table says, each with one check in `setup_guide.py` (`has_area_prices` reads `area_rates.get_rate_rows`, so a slice whose price expired clears it; `has_area_limits`; `has_packages`: three enabled Product Bundles whose parent is in **Offer Packages**; `has_add_on_prices`: every enabled **Offer Add-ons** item has a price in its stock unit through `pricing.get_selling_rate`; `has_offer_questions`: a running New clients Campaign with a Campaign Question; `has_follow_up_settings`; `has_crews_and_target_rate`: at least one active zone, all with a crew, and the Company's **Default target rate per man-hour**; `has_invited_customer`: a Portal User row on a Customer). The doc events now also watch Item, Item Price, Product Bundle, Campaign, Customer and Evergro Portal Settings. The workspace has the shortcuts of Decision 6 (Route Zone, Campaign, Evergro Portal Settings, Standard Selling prices as an Item Price shortcut with the price list filter, Service Visit, Subscription, Portal Rollout, Waitlist by area) and a **Staff guides** card. Tests: `test_setup_guide.py` 20 pass on `test-portal.local` (each check both ways through a savepoint, and a saved settings record ticks its step). By hand on `evergro.local` as `walkthrough-staff@example.com` (session, Sales Manager) in Chromium at 1280 px light and dark: the guide shows nine steps ticked, **Choose who follows up** and **Set the crew and the target rate** open (dev has no follow-up agent, and its zones have no crew); saving the settings with an agent ticked step 9 and putting it back unticked it. At 414 px the workspace shows the shortcuts and the staff guides but no guide: Frappe's onboarding block does not render on a phone (`blocks/onboarding.js`, `if (frappe.is_mobile()) return`). As the Sales Manager, the shortcuts Item Price, Evergro Portal Settings, Service Visit and Portal Rollout are hidden and the **Set the area prices** button answers "No permission for Page", because that role has no read on those doctypes; as Administrator every Go to Page button opens its list with the step's message. Screenshots `evergro-setup-guide-desk-light/-dark.webp`, `evergro-workspace-phone-light/-dark.webp`; guide `docs/guides/set-up-a-new-site.md` (same order), `docs/index.md`, `where-to-find-it.md`. Changed from the plan: the Go to Page steps open the plain lists (`app/item-price`, `app/item`) and their message says which filter to set, because Frappe's `set_route` takes a query string as part of the page name and failed; the staff guides link to the guide files on GitHub, because the Wiki has no pages yet (decisions #91 to #94).
