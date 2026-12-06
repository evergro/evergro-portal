# Before and after photos on the quotation

Date: 2026-12-06
Status: **Done** (2026-12-06): squash merged into local `main`; the owner checks it after.

## Problem

A quote line for a job with an instant result (clean-up, mulch, GreenCare, pavement weed control) is only words and a price. The customer cannot see what the work does, and staff have nowhere to keep a good before and after pair for the service.

## Goal

Staff add a before photo, an after photo and a short caption to an Item in Desk. A line of the quotation page whose item has a pair shows a before and after block. Nothing else shows it: not the offer, the price page, emails or the PDF. One service function, `get_before_after(item_code)`, is the single place any later feature (the owner mentions an AI upsell) reads the pair from.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where the pair lives | On the Item, not on the quote line: it describes the service, and every quote for it reuses it |
| 2 | Standard field? | Item has one `image` field and no before/after pair. `image` stays the item picture. Three custom fields are added (see Data) |
| 3 | Optional | A line shows the block only when the item has both photos. One photo alone shows nothing (a lone "after" is not a comparison) |
| 4 | Guests and private files | Only a public file (`/files/...`) is returned. A private file (`/private/files/...`) is never made public and never returned, so the block is left out. The guide tells staff to upload public images (assumed, owner away) |
| 5 | Payload | `serialize_line` adds `beforeAfter`: `{before, after, caption}` or `null`. It is on the quotation page payload only (guest link and portal), both through `quote_link.serialize_quote` |
| 6 | Single reader | `portal.services.before_after.get_before_after(item_code)` returns `{before, after, caption}` or `None` |
| 7 | Component | `components/BeforeAfter.vue` (used for visit photos) gets optional props `caption`, `beforeAlt`, `afterAlt` and `lazy`. Its default look is unchanged. The quote block uses it with lazy loading and width and height attributes |
| 8 | Accessibility | The two photos have alt text built from the item name and caption, and the Before and After labels are visible text. The block is not interactive, so keyboard and touch need nothing extra (assumed: no drag slider, because a slider is harder to use by touch and keyboard than two photos side by side) |
| 9 | Demo photos | Drawn by `portal.tests.seed_before_after.seed_demo_photos` on a `*.local` site only; no patch, so production never gets fake photos |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Item` | Standard | Holds the pair | `custom_before_image`, `custom_after_image`, `custom_before_after_caption`, section `custom_before_after_section`. `image` is one picture; `website_image` is the website's copy of it |
| `Quotation Item` | Standard | The line | None: the pair is read from the item |

## Data

Custom fields on `Item`, in the fixtures after `brand`: `custom_before_after_section` (Section Break, collapsible, "Before and after photos"), `custom_before_image` (Attach Image), `custom_after_image` (Attach Image), `custom_before_after_caption` (Data). Listed in `data-model.md`. No patch.

## Phases

### Phase 1: the pair on the quote, end to end

- Build: fixtures, `get_before_after`, `beforeAfter` in the payload, the block on the quotation page, the seed helper, docs.
- Check automatically: backend tests (pair, absent, one photo, private file, guest and portal), Vitest for the block, Playwright on `/quote/<name>?key=` and `/portal/quotes/<name>`.
- Check by hand: on `evergro.local` open a seeded quote at 414 and 1280 px.

## Tests

- Backend: `portal/tests/test_before_after.py`.
- Vitest: `BeforeAfter.test.ts`, `QuoteLines.test.ts`.
- Playwright: `quote-before-after.spec.ts`.

## Out of scope

The AI upsell itself, a drag slider, showing the pair on the offer, price page, emails or PDF, and uploading photos from the portal.

## Open questions

None. Assumptions are in Decisions 4, 8 and 9.

## Progress

- 2026-12-06: Spec written.
- 2026-12-06: Phase 1 built. Fixtures and migrate on `evergro.local` and `test-portal.local`; `before_after.get_before_after`; `beforeAfter` on `serialize_line` (and `keys.json`); `QuoteBeforeAfter.vue` on `QuoteLines.vue`; `BeforeAfter.vue` takes `beforeAlt`, `afterAlt` and `lazy` and now has width and height attributes (the visit photos look the same). Demo photos with `bench --site evergro.local execute portal.tests.seed_before_after.seed_demo_photos` (it also makes Item `SRV-MULCH` on dev, because dev had no mulch item). Changed from the plan: the Desk section is collapsed by default, so empty items stay tidy. Docs: guide and screenshots. Photos on production: staff upload public images in Desk.
