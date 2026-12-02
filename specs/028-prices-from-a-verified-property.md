# Prices from a verified property

Date: 2026-12-02
Status: **In progress** (Phases 0 to 2 done). The money engine that spec 029 (sign-up) and spec 033 (member offers) reuse. Build it before them.

## Problem

The sliced price list (spec 025 Decision 27) prices only a guest's own, unchecked drawing in the offer flow. Once staff tick **Verified by staff** on an Address, nothing uses that checked drawing: the office still types a Quotation by hand (production: `SRV-MAINT-WEEKLY` at R200 to R300 a visit, times 4, on `Standard Selling` or a `Legacy …` price list), and a customer's property page shows no price. The owner asked that the price list apply to anyone whose drawing of grass, paving and beds is verified (2026-12-02).

## Goal

From a verified Address, staff make a correct Quotation in one click, priced by the same engine and the same Item Prices the offer flow uses, and turn an accepted Quotation into a Subscription in one more click. A customer whose extra property is verified but has no plan sees its price in the portal and can start the plan themselves. Existing subscriptions keep their price.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Who the price applies to (owner) | Every **verified** Address without a live subscription: a lead's or a customer's. An Address with a live subscription keeps its plan's price until the owner changes it (roadmap 7.3: existing customers move to the area price at the next annual price date, a separate decision) |
| 2 | One engine | `offer_pricing.get_packages(areas, frequency)` prices the guest flow, the staff quote and the portal. Areas come from the Address's own fields (worked out on the server from the shapes, spec 019), never from a browser |
| 3 | One reader of a price | `pricing.get_selling_rate(item_code, on_date)`: the `Standard Selling` Item Price of the item in the item's stock UOM, valid on that date (`valid_from` empty or not after it, `valid_upto` empty or not before it), newest `valid_from` first. It replaces the readers in `area_rates` and `offer_pricing.get_add_on_price`. Found on production 2026-12-02: `SRV-MAINT-WEEKLY` has two Standard Selling prices (R237.50 per Month and per Visit) and `SRV-PAVE-WEED-ADDON` has R0.58 per Square Meter while its plan costs R60 a month; the old reader took whichever row came first |
| 4 | The staff action | **Make quotation** on the Address form (button group **Evergro**), shown only when **Verified by staff** is ticked and the Address is linked to a Customer. A dialog asks the package, the frequency and the add-ons, with the three prices shown live, the recommended one marked (spec 026 rule without answers: the measurement floor) |
| 5 | A lead's property | When the Address is linked to a CRM Lead and no Customer, the button is **Make customer** first: it makes the Customer from the lead (name, phone, email; named by spec 022), links the Address and the Contact to it and sets the lead **Converted**. The same service makes the customer at sign-up (spec 029). Quotation to a CRM Lead is not possible: ERPNext's Quotation takes Customer, Lead (ERPNext) or Prospect |
| 6 | The Quotation | Standard: `quotation_to` Customer, `selling_price_list` Standard Selling, `shipping_address_name` the property (the standard field for where the service is delivered), `campaign` from the lead's offer when known (standard field). Lines, all monthly: the package line (`PKG-…`, rate 0, **quantity = visits a month** so the quote carries its frequency, decisions #63, description "Standard package, weekly, 4 visits a month"), one line per slice item the areas reach (qty = whole m² in the slice × visits a month, rate from the price list, UOM Square Meter), the flat monthly lines (GreenCare, qty 1), the minimum call-out top-up when it applies, the add-ons (qty 1). Saved as Draft for staff to check and submit; spec 020 then follows it up |
| 7 | Whole square metres | Each slice quantity is rounded to whole m² before it is multiplied, in the engine too, so the quote, the subscription (Subscription Plan Detail `qty` is an Int) and the offer screen show the same rand. The difference is under R1 a visit |
| 8 | Minimum call-out | When a visit sums under the minimum (R250), one line `CHG-CALLOUT` "Minimum call-out top-up" carries the difference: Item Price **R0.01** a unit and qty = the top-up in **cents** × visits a month (changed in Phase 1: a R169.20 top-up is not a whole number of rand, decisions #59). Explicit on the invoice, priced by the list. The same pattern carries a fortnightly uplift if the owner ever sets one (`CHG-FORTNIGHTLY`); it is 0 today, so the line is not made |
| 9 | Subscription Plans | Seeded by a patch, one for each priced item and frequency, all **Based On Price List** `Standard Selling`, billed monthly: the six slice items (lawn ×4, paving, beds) × weekly and fortnightly (`custom_visits_per_month` 4 or 2); GreenCare ×3 (visits 1); the three packages × two frequencies (rate 0, visits 4 or 2); `CHG-CALLOUT` × two frequencies; and an add-on plan only where none exists for the item (production has **Standard Weed Control Add On**). Plan names are plain ("Lawn, first 200 m², weekly"). A new price is a new Item Price; plans never hold money |
| 10 | Start the subscription | **Start subscription** on a submitted Quotation that has a package line. A dialog asks the start date (default: the next open day of the Address's zone, spec 021 `get_next_open_day`, at least `first_visit_lead_days` from today). It makes the Subscription: the customer, one plan row per quote line (qty from the quote), `custom_service_address`, `custom_create_service_visits` on, `custom_quotation` set, invoice at the beginning of the period. The billing day (spec 016) sets the due date |
| 11 | Stop chasing an accepted quote | `Quotation.custom_subscription` (Link Subscription, read only, set when the subscription is made; changed in Phase 0 from `Subscription.custom_quotation`, decisions #58: a Notification condition cannot call `frappe.db`). The three Quote Follow-up Notifications (spec 020) get `and not doc.custom_subscription` in their condition, so the Notification stays the one owner of who is chased and the daily ToDo job follows it unchanged |
| 12 | Visit budget with many lines | Today the budget (spec 006) needs one plan item per subscription. For a subscription with a package line: the visit's `service` is the package item, and revenue per visit is the sum, over plan rows whose plan's visits a month equals the visit frequency, of the row's monthly amount ÷ its visits a month. GreenCare (1 a month) is left out of the weekly visit. The target rate per man-hour comes from the package item or the Company, as today |
| 13 | Ask staff to verify | When a customer saves a drawing in the portal, or a guest's request makes an Address (spec 027), and it is not verified, one open ToDo "Check the drawing of {address}" goes to the **Quote follow-up agent** (a second save adds nothing while one is open). A price for a person depends on it |
| 14 | The customer's property page | A property with no live subscription: verified shows **Your price** (the three packages, the recommended one first, from Decision 2) and **Start this plan**; not verified shows "We check your drawing within a working day, then show your price here." A property with a live subscription shows no price (unchanged, spec 019 Decision 15) |
| 15 | Start this plan (customer) | The logged-in customer chooses package, frequency and start date (the zone's open days); the same service as Decision 10 makes the Subscription. It needs a saved card with recurring consent (spec 009); without one the card page opens first and returns. Ownership of the property is checked (spec 003) |

## Doctypes

| Doctype | Standard or ours | What it does here | New field or record, and why |
| :--- | :--- | :--- | :--- |
| `Address` | Standard (spec 019 fields) | The verified drawing and the areas | None |
| `Item`, `Item Price`, `Price List` | Standard | The rates (`Standard Selling`) | New item `CHG-CALLOUT` (in the spec 025 table, never seeded) with an Item Price R0.01 (a cent). UOM **Month** for the monthly add-ons (decisions #60). A setting holding the top-up was considered: it would put money outside the price list |
| `Product Bundle` | Standard | What each package prices | None |
| `Quotation`, `Quotation Item` | Standard | The staff quote | None: `shipping_address_name` and `campaign` are standard |
| `Subscription Plan` | Standard (`custom_visits_per_month`, spec 006) | One per priced item and frequency | New **records** only |
| `Subscription`, `Subscription Plan Detail` | Standard | The plan the customer pays | None |
| `Quotation` | Standard | The accepted quote | New field `Quotation.custom_subscription` (Link Subscription, read only, allow on submit): the follow-up Notification reads only the Quotation, so it must say a subscription came from it (decisions #58). Considered: making a Sales Order from the quote (standard Quotation → Sales Order sets the quote **Ordered**), rejected because a monthly service is a Subscription, not an order to deliver |
| `Customer`, `Contact`, `CRM Lead` | Standard | Make customer from a lead | None |
| `Notification` | Standard (spec 020 fixtures) | The follow-up stops for an accepted quote | Condition changed |
| `ToDo` | Standard | Ask staff to verify a drawing | None |
| `Route Zone` | Ours (spec 021) | The default start day | None |
| `Service Visit` | Ours (spec 006) | Budget with many plan lines | None |
| `Evergro Portal Settings` | Ours | `first_visit_lead_days` | New Int, default 2: the working days staff have to verify a drawing before a first visit. No standard setting holds it |

## Data

- `Quotation.custom_subscription` (Link Subscription, read only, allow on submit, no copy).
- `Evergro Portal Settings.first_visit_lead_days` (Int, 2).
- Records by patch `seed_offer_subscription_plans` (safe to run twice, never overwrites): item `CHG-CALLOUT` and its Item Price, the Subscription Plans of Decision 9.
- API (customer): `Property` gains `offer: {isVerified, packages, recommendationId} | null`; new `start_property_plan(property_id, package, frequency, add_ons, start_date)`. Desk methods (Sales User, System Manager): `make_quotation(address, package, frequency, add_ons)`, `make_customer_from_lead(address)`, `start_subscription(quotation, start_date)`.

## Phases

### Phase 0: facts

- On `evergro.local`: does `get_plan_rate` (Based On Price List) honour the Item Price UOM and validity dates? Does a Notification condition accept `frappe.db.exists` (safe globals)? What does the budget do today with two plan items? On production (read only): the Item Prices of every item the offer uses, by UOM and date (done 2026-12-02 for this spec: see `decisions-2026-12-02.md`).
- Check by hand: the answers are in Progress.

### Phase 1: one price reader and the staff quotation

- Build: `get_selling_rate` and its callers, whole m² slices, `CHG-CALLOUT`, **Make customer**, **Make quotation** with the dialog.
- Check automatically: two Item Prices in different UOMs pick the stock UOM; a future price is ignored until its date and an ended one after it; the worked example of spec 025 still gives R435, R479 and R2,456 (rounding changes nothing there) and a 150.6 m² lawn rounds to 151; a 100 m² lawn quotes R80 + a R170 top-up line a visit; the quote has the package line, slice lines with qty m² × 4, GreenCare for Premium and the add-ons, on Standard Selling, with `shipping_address_name`; the button is refused on an unverified Address; make customer from a lead links the Address and sets the lead Converted, and twice makes one Customer.
- Check by hand: verify the demo Address, **Make quotation**, Premium weekly, read the lines and the total against the offer screen for the same drawing.

### Phase 2: plans and the subscription from the quote

- Build: the plan seed, **Start subscription**, `custom_quotation`, the Notification conditions, the budget for many lines.
- Check automatically: the seed twice makes each plan once and skips an add-on that has a plan; the subscription has one row per quote line with the same qty and the first invoice equals the quote total; the address, visits check and quotation are set; the start date defaults to the zone's next open day not sooner than the lead days; a quote with a subscription is no longer in the Notification's documents (fails without the condition); a weekly visit's revenue is the weekly lines only and its service is the package item.
- Check by hand: start the subscription from the Phase 1 quote, **Create visits now**, see the visits on the customer's Schedule and the budget on a visit.

### Phase 3: the customer sees and starts a price

- Build: the verify ToDo, `Property.offer`, the **Your price** card and **Start this plan** on `PropertyView`, `start_property_plan`.
- Check automatically: a customer save of shapes makes one open ToDo; a verified property with no plan has three packages, one with a plan has `offer` null; another customer's property is refused; no card sends to the card page; a start makes the subscription and a second start for the same property is refused.
- Check by hand: as the demo customer at 414 px in WebKit and on a laptop; screenshots `property-price-phone-light.webp`, `address-make-quotation-desk-light.webp`, `quotation-start-subscription-desk-light.webp`; guides `docs/guides/quote-from-a-verified-property.md` (staff) and an update to `set-up-a-property.md` (customer).

## Tests

`portal/tests/test_pricing_reader.py`, `test_property_quotation.py`, `test_offer_subscription.py`, `test_visit_budget.py` (many lines), Vitest for the price card, `frontend/e2e/property-price.spec.ts`.

## Out of scope

- Moving existing subscribers to area prices, and the 1 March notice (owner's decision, a later spec).
- The quote link page for customers (spec 035).
- Prices for hedges and once-off work beyond the add-on items.

## Open questions

None blocking. Assumed: Decisions 7 (whole m²), 8 (R1 top-up line) and 14 (no price shown while a subscription is live).

## Progress

- 2026-12-02: Spec written from the owner's question of 2026-12-02 (item 1) and the production read of the same day.
- 2026-12-02: **Phase 0 done (facts on `evergro.local`).** (1) ERPNext's `get_plan_rate` for a Based On Price List plan calls `erpnext.utilities.product.get_price`, which takes the first Item Price of the item in the list with no unit and no date filter (decisions #57: the invoice reads our reader). (2) A Notification condition is evaluated with `get_context(doc)`: only `doc`, `nowdate` and `frappe.utils`. `frappe.db.exists(...)` raises `AttributeError: 'frappe' object has no attribute 'db'` (tried with `safe_eval`), so D11 moved the link to the Quotation (decisions #58). (3) The visit budget with two plan items and no `service` throws "has no plan for the service"; with `service` set it counts only that item's rows. (4) Production was not read again: this agent has no SSH permission; the facts of the morning read (decisions file) are used. Dev had no UOM Month, every add-on in Nos, and the clean-up priced like a monthly add-on.
- 2026-12-02: **Phase 1 done.** `pricing.get_selling_rate` (stock unit, valid on the day, newest first) replaces `area_rates.get_rate` and the add-on reader; areas are whole m² in `area_rates` (150.6 → 151); the clean-up says "R650 once-off" (an add-on is monthly only when its unit is Month, decisions #60; types gain `OfferAddOn.onceOff` and `OfferPackage.monthlyExtraItem`); `CHG-CALLOUT` at R0.01 (decisions #59); `lead_customer.make_customer_from_lead` and `property_quotation` (prices, lines, Draft Quotation with `shipping_address_name` and the lead's offer Campaign); Desk methods in `portal.api.staff`; the **Evergro** button group on Address (**Make customer** for a lead's verified property, **Make quotation** with the live price dialog). Tests: `test_pricing_reader.py` (8) and `test_property_quotation.py` (12) pass, with `test_offer_pricing`, `test_offer_api`, `test_offer_waitlist`, `test_area_pricing`. By hand on `evergro.local` as `walkthrough-staff@example.com`: the demo customer's second property (seed `e2e_seed.seed_property_price`, the spec 025 worked example at the park) → **Make quotation** shows Essential R1,740, Standard R1,916 (recommended), Premium R2,456; Premium weekly with the poop scoop made `SAL-QTN-2026-00001` at R2,706.00, the same as the offer screen plus R250. Changed from the plan: the call-out unit, the once-off rule and Customer Group Residential (decisions #59 to #61).
- 2026-12-02: **Phase 2 done.** The patch `seed_offer_subscription_plans` makes 27 plans on a fresh site (slices and `CHG-CALLOUT` × weekly and fortnightly, the three packages × two, GreenCare × 3 monthly, the monthly add-ons without a plan), all Based On Price List; the clean-up gets none (once-off). `offer_subscription.make_subscription` and `start_subscription` (one plan row per quote line with its quantity; a once-off add-on is left off and named back to staff); `Quotation.custom_subscription` (decisions #58) and the three Notification conditions `... and not doc.custom_subscription`; `Evergro Portal Settings.first_visit_lead_days` (2); `EvergroSubscription.get_items_from_plans` reads price list plans with the portal's reader (decisions #57); the budget of a package subscription (service = the package, revenue = the lines at the package's visits). **Start subscription** in the Evergro group on a submitted customer Quotation with a property; the dialog offers the zone's next four open days. Tests: `test_offer_subscription.py` (9) and `test_visit_budget.py` (2) pass, with `test_service_visit`, `test_quote_follow_up`, `test_visit_schedule`, `test_subscription_override`; the follow-up test fails with the old condition (checked on `test-portal.local`). By hand as `walkthrough-staff@example.com`: Premium weekly with the poop scoop → `SAL-QTN-2026-00001` R2,706 → submit → **Start subscription** (default Tuesday 8 December, the Demo Tuesday zone's next open day two days ahead) → `ACC-SUB-2026-00030` → **Create visits now** made four Tuesday visits, service `PKG-PREMIUM`, revenue R479 a visit, 1.92 hours at R250. Changed from the plan: the package line's quantity is the visits a month (decisions #63); the walk-through staff user also has **Accounts Manager** (decisions #64); the dev Company's default target rate was set to R250 by hand (setup guide step 10; the first Create visits now said so).
