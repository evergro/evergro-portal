# Staff setup guide

Date: 2026-12-02
Status: **Draft.**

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
| 11 | Invite your customers | View Report `Portal Rollout` | At least one customer has a portal login | The portal is for them |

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
