# One line per package

Date: 2026-12-22
Status: **Phases 0 to 3 merged locally 2026-12-22, not deployed. Phases 4 to 7 built 2026-12-23 on branch `feat/070-phases-4-to-7`, not merged.** Source: the approved design of 2026-12-22 (`~/frappe-bench/.claude/status/design-packages-and-subscription-plans-2026-12-22.md`), checked here against the code. Where the two differ, this spec wins and the difference is listed under Open questions.

## Problem

A yard maintenance option is 4 to 7 rows (a zero-price package row, lawn and paving slices, GreenCare and a call-out top-up in cents), so staff cannot read a quote or invoice, and cannot raise or hand-set a price: the minimum and the call-out do not follow the price list. The owner needs one line per package, with a price that is the same on the quote, the first invoice and every later one until someone deliberately changes it.

## Goal

A quote shows one line for each package and frequency, the accepted line becomes one Subscription Plan row with quantity 1, and every invoice bills the customer's own dated price for that property. Staff can set a price by hand with a reason, give a discount, raise prices with notice, and no live customer's bill changes when the old subscriptions move over.

Words: titles, plan names, pills and invoice lines say **Weekly** and **Biweekly**; sentences say "weekly" and "every two weeks"; a home is a **yard** and a business is a **property**. The stored frequency value stays `Fortnightly` (spec 060 Decision 2).

## How it works today (checked in the code)

All paths are under `portal/services/` unless they say otherwise. Line numbers are as of commit `7f0c5d8`.

| Fact | Where |
| :--- | :--- |
| Quote lines are a zero-price package row whose quantity is the visits a month, one row per lawn, paving and bed slice, GreenCare, the call-out top-up and add-ons | `property_quotation.py:73-92`, `:138-172` |
| A package price is sliced rates, then the fortnightly uplift, then the minimum visit (a setting, not an Item Price), plus GreenCare; Standard is placed between Essential and Premium by a setting | `offer_pricing.py:61-84`, `:146-180` |
| Accepting and staff **Start subscription** pass only item and quantity. The quoted rate is dropped, so the subscription bills the price list of the day of each period, not the quote | `quote_accept.py:101`, `offer_subscription.py:245` |
| The invoice rate is read per plan row at the period start by `pricing.get_plan_rate(plan, date)`. No customer and no property is passed | `portal/overrides/subscription.py:40-44` |
| `get_selling_price` does not filter on the Item Price `customer`, so a customer's price would be read as everyone's | `pricing.py:27-40` |
| `get_plan_rate` returns 0 when the item has no price at all, and None when it has prices but none valid. On None the override keeps ERPNext's own rate, and ERPNext's `get_price` takes the first Item Price of the item whatever its customer | `pricing.py:54-70`, `apps/erpnext/erpnext/utilities/product.py:13-29` |
| ERPNext refuses two Item Prices with the same item, price list, unit, `valid_from`, customer, supplier, batch and packing unit. There is no address in that key. `before_save` overwrites `reference` with the customer | `apps/erpnext/erpnext/stock/doctype/item_price/item_price.py:98-115`, `:135-136` |
| On a Sales Invoice or Quotation, ERPNext fills an empty `price_list_rate` from the customer's newest Item Price and shows the difference from `rate` as a discount or margin | `apps/erpnext/erpnext/stock/get_item_details.py` `get_item_price`, `controllers/taxes_and_totals.py` `calculate_item_values` |
| One customer may have a plan on each of their properties: the "already has a running plan" check is per address | `offer_subscription.py:183`, `make_subscription` |
| Every package Item in group `Offer Packages` is offered on the offer page and gets a weekly and a biweekly plan seeded | `offer_pricing.py:87-93`, `offer_subscription.py:28` |

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | What is sold | 3 packages (Essential, Standard, Premium) by 2 frequencies: 6 Items (owner) |
| 2 | Item codes and names | `PKG-YARD-<ESSENTIAL\|STANDARD\|PREMIUM>-<WEEKLY\|BIWEEKLY>`, named `<Package> Yard Maintenance - <Weekly\|Biweekly>`, unit Month, group `Offer Packages`. Business packages use `PKG-PROPERTY-...` and "Property Maintenance" (phase 7) |
| 3 | The old `PKG-ESSENTIAL/STANDARD/PREMIUM` | Kept enabled as the package **definitions**: their Product Bundle says what a package includes, and campaigns, questions, deals and quote option ids (`plan:PKG-STANDARD:Weekly`) keep naming them |
| 4 | Item to definition | A child table **Offer Package Option** on Evergro Portal Settings (definition, frequency, sellable Item). Explicit config, not a naming rule. `get_package_items` excludes the Items in its `item` column, else the six show on the offer page |
| 5 | One plan each | One monthly Subscription Plan per sellable Item, plus its ", paid yearly" twin (spec 043), `custom_visits_per_month` 4 or 2, plan name = Item name, plan row quantity 1 |
| 6 | The price | One dated standard `Item Price` row per customer **and property**, in Standard Selling, written when the plan is made. A package Item has no generic price |
| 7 | Two properties | New field `Item Price.custom_property`, and an `override_doctype_class` on Item Price that adds it to ERPNext's duplicate check. See Open question 1 |
| 8 | The rate card | Slice, GreenCare and add-on rates stay Item Prices as today. The price is worked out by today's one function (`offer_pricing.get_packages`); the minimum charge is applied there once. No minimum line, no call-out line |
| 9 | Quoted equals billed | The quoted rate is written to the customer's row. Accept never re-prices |
| 10 | What one line must still remember | The price row stores the parts other features need: the visit amount (price without GreenCare), the referral base (what the referral item group's slices came to) and the GreenCare Item. Without them discounts, visit hours and visit tasks change (see phase 1) |
| 11 | No price | A plan whose package Item has no row for the customer and property is an error naming item, customer, property and date. Never ERPNext's fallback, never 0 |
| 12 | Hand price | Locked until staff clear it, flagged **Custom**, with a reason, a review date 12 months on, and a floor of visits times the minimum visit charge, below which a Sales Manager approves (owner) |
| 13 | "Cheaper than the list" | A discount (percent or amount) on the Subscription, never a changed price row (owner). Own fields, see Open question 5 |
| 14 | Price increase | A submittable **Price Increase** with preview, effective date at least 30 days away, notice, and undo (owner) |
| 15 | Moving old subscriptions | A command staff run by hand, dry run by default, that writes nothing if any figure would change (owner). Not an entry in `patches.txt`: the deploy runs `migrate` by itself and a patch has no dry run |
| 16 | Old open quotes | A quote whose package row is a definition Item takes the old accept path; a sellable Item takes the new one. The old path is deleted a month after release |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Item` | Standard | The six sellable Items; the rate card Items | Records only |
| `Product Bundle` | Standard | What each definition includes | None |
| `Subscription Plan` | Standard | One per sellable Item, price determination "Based On Price List" | Records only |
| `Item Price` | Standard | The customer's dated price | Custom fields below. Standard `customer`, `valid_from`, `valid_upto`, `note` (the price basis in words) are used as they are. `reference` cannot be used: ERPNext overwrites it. ERPNext has no property on a price and no place for why or how a price was set |
| `Quotation`, `Quotation Item` | Standard | The six option rows and the add-ons | `custom_price_basis`, `custom_price_parts`, `custom_is_custom_price`: no standard field says how a rate was made or that a person typed it, and the parts must be the quoted ones, not re-worked at accept |
| `Subscription` | Standard | One package row plus add-on rows | `custom_discount_percent`, `custom_discount_amount` (phase 4). The standard `additional_discount_amount` is owned and overwritten daily by referrals (`referrals.py:167`), and a yearly invoice zeroes `additional_discount_percentage` (`first_invoice_discount.py:52`) |
| `Sales Invoice` | Standard | One line per package | None. Invoices already made are never touched |
| `Offer Package Option` | Ours, child table | Decision 4 | New: a Product Bundle lists parts, not sellable variants. Item Variants were considered: ERPNext refuses a price on a template and adds attributes we do not need |
| `Price Increase` | Ours, phase 6 | One deliberate, dated, undoable raise | New: Desk's Item Price import has no preview, notice or undo |
| `Evergro Portal Settings` | Ours | The option table; `price_review_months` (12), `price_increase_notice_days` (30) | Two Int fields and one table |

## Data

Each goes into `data-model.md` in the phase that adds it. Custom fields are fixtures and need their name in the `fixtures` filter in `hooks.py` (spec 064 learnt this).

| Doctype | Field | Type | Phase |
| :--- | :--- | :--- | :--- |
| `Item Price` | `custom_property` | Link Address | 1 |
| `Item Price` | `custom_price_source` | Select: Rate card, Custom | 1 |
| `Item Price` | `custom_visit_amount`, `custom_referral_base` | Currency, per month | 1 |
| `Item Price` | `custom_extra_item` | Link Item (the GreenCare size) | 1 |
| `Item Price` | `custom_reason`, `custom_review_date` | Small Text, Date (who and when are the standard `owner` and `creation`) | 3 |
| `Quotation Item` | `custom_price_basis`, `custom_price_parts` | Small Text, JSON hidden | 2 |
| `Quotation Item` | `custom_is_custom_price` | Check | 3 |
| `Subscription` | `custom_discount_percent`, `custom_discount_amount` | Percent, Currency | 4 |

Records: 6 Items, 12 Subscription Plans and 6 option rows, made by a patch that is safe to run twice. Plan names are unique (`autoname: field:plan_name`) and today's package plans may already be called "Standard Yard Maintenance - Weekly" (`offer_pricing.get_package_plan_name`). The patch first renames such an old plan to "<name> (before one line)" with `frappe.rename_doc`, which keeps every link and changes no price. This relaxes spec 060 Decision 3, see Open question 8.

`services/package_price.py` (new) is the only writer and reader of customer rows: `get(item, customer, property, on_date)`, `set(...)`, `get_problem(...)`. Rules: the row matches customer and property exactly, and a row with no property serves only a subscription with no service address. A new plan's row is valid from the day it is written (never the later start date, or the portal has no price before the first visit). A change of plan writes its row valid from the next period start. A screen reads the price on the later of today and `current_invoice_start`. Saving the same item, customer, property and `valid_from` again updates that row only when no submitted invoice has used it, else it is an error. A package price is rounded to cents.

## Phases

Deploy rule: phase 0 may go to production on its own. Phases 1 and 2 go together: after phase 1 alone nothing sells the new Items, and after phase 2 new sales use them.

### Phase 0: a customer's price is read as that customer's only

- Build: `pricing.get_selling_price` ignores rows with a `customer`; the "has any price" check in `get_plan_rate` does the same, so its 0 and None answers stay as today. Nothing else.
- Check automatically: a unit test in `test_pricing_reader.py`: a generic row and a newer customer row, the generic is read; an item with only a customer row reads as no price. Revert, see it fail, restore.
- Check by hand: on `evergro.local` save an Item Price with a customer for `SVC-LAWN-SM` in Desk, open an offer page and see the same price, delete the row. Before production, the owner or an agent he allows counts Item Prices that have a customer in Standard Selling and in each plan's price list: a live plan that relies on one would change price (Open question 9).

### Phase 1: one customer, one row, one invoice line

- Build: the Item Price fields and the override; `package_price.py`; the option table, the seed patch and the `get_package_items` and `seed_plans` exclusions. `pricing.get_plan_rate` takes customer and property for a package Item and reads only the customer row. `EvergroSubscription.get_items_from_plans` passes `self.party` and `custom_service_address`, sets `rate` and `price_list_rate` to the same figure (so ERPNext shows no invented discount from another property's row), sets the description ("Standard Yard Maintenance - Weekly, 4 visits a month") and raises Decision 11's error. A yearly twin bills 12 times the month's price, as today.
- Build, so that a one-row plan behaves as today's rows do: every reader of a subscription passes customer and property (`plan_access.get_rows_price`, `member_offer_plans.get_monthly_price`, `notification_events`, `referrals.get_standard_visit_total`, `verified_price.get_rows`, `visit_budget`). Visit revenue is the visit amount divided by visits, not the whole price (today GreenCare is left out). The referral base is `custom_referral_base`. The birthday month (`birthday_month.py:117-121`) and first-invoice percents (`first_invoice_discount.py:146-149`) take their percent of the visit amount only, applied to the line as percent times visit amount over price. `birthday_month.has_premium` maps the Item to its definition. `visit_tasks.get_tasks` takes the tasks of the definition and of its bundle's Items every visit, and of the GreenCare Item on the first visit of the month. `service_names` and `properties.get_shown_rows` show a sellable Item's name once, without adding "yard maintenance" or the frequency a second time.
- Check automatically: the invoice is one line, quantity 1, the row's rate; a row from next month does not change this month; no row is the named error and nothing is billed; two properties of one customer with the same Item bill their own prices; ERPNext's duplicate check still refuses two rows for the same property and day; monthly price, referral amount, birthday discount, budgeted hours and visit tasks equal those of the same property's old-shape subscription, for all 6 Items.
- Check by hand: on `evergro.local` make a price row and a subscription for a QA customer in Desk; open the invoice (one line, no discount column value), the portal plan card, and a Service Visit (tasks and budgeted hours as before).

### Phase 2: one-line quote, accept and first invoice

- Build: `property_quotation` makes six option rows (dearer ones only for an upgrade) plus optional add-ons, each with `rate` = the month, `price_list_rate` = `rate`, the basis text and the price parts; an unpriceable option (GreenCare over its largest size) is left out. A package line's rate that differs from its parts is refused at submit until phase 3 exists. `quote_link.serialize_line`, `quote_print.get_option_label` (which prints "Fortnightly" today, `quote_print.py:28`) and the frequency readers stop using the row quantity (`quote_link.py:101`, `:237`). Offer sign-up, quote accept, **Your price** (`property_plan.start_plan`) and staff **Start subscription** pass the rate and parts to `make_subscription`, which writes the price row (one owner for all four). `get_plan_rows` takes the plan of each line's Item, and visits come from the plan (`offer_subscription.py:136`). `verified_price` reads the frequency from the plan (`verified_price.py:75`).
- Build, the changes of plan: `plan_change.get_current` and `plan_upgrade` map the Item to (definition, frequency); "dearer" compares with what the customer pays, not today's rate card; the pending change carries item, amount and parts, and the price row is written at accept, valid from the next period start. `member_offer_plans.get_upgrade` does the same. An old-shape subscription still upgrades, and lands on the new shape.
- Check automatically: quoted amount equals the first invoice for each of the 6 options, weekly and yearly, with and without add-ons and a first-invoice offer, and `sign_up_payment.get_choices` shows the same; a rate card edit after the quote does not change what accept writes; an upgrade leaves this period's invoice alone and bills the new price in the next; an old open quote still accepts in the old shape; rewritten `test_property_quotation`, `test_quote_choices`, `test_offer_sign_up`, `test_plan_upgrade`, `test_quote_link`; Playwright `offer-sign-up` and `quote-link`.
- Check by hand: on port 8002 sign up, open the quote link at 414 px in WebKit (six choices, one line each, one total, "Biweekly" in the pills), accept, read the invoice PDF and email, then upgrade as the QA customer and read the notice.

### Phase 3: a hand price

- Build: a Desk action **Quick quote** on Lead, Customer and Address: packages and frequencies, a monthly price for each, one reason. No verified drawing needed, but the property needs a Route Zone to be accepted. Rows are flagged Custom with basis "Set by hand: <reason>, <staff>, <date>". Staff type the GreenCare size for Premium; the parts are visit amount = price less GreenCare's list price, referral base = visit amount. Below the floor only a Sales Manager may submit, with a reason. Accept writes a Custom row with reason and review date. Upgrade, the member upgrade and **Your price** are refused with "Your price was agreed with us. Please call or WhatsApp us." Also **Set price by hand** and **Return to rate card** on the Subscription, each from the next period start.
- Check automatically: the floor refuses a Sales User and allows a Sales Manager with a reason; accept writes a Custom row with reason and date 12 months on; a rate card edit does not change it; upgrade refuses; return to rate card does not touch the current period.
- Check by hand: quick quote for an unverified address, accept from the link, read the invoice, try to upgrade as that customer.

### Phase 4: discounts and the price report

- Build: the two Subscription discount fields, added to the invoice's `discount_amount` in one Sales Invoice hook after the referral, birthday and yearly parts (monthly: percent of the total after line discounts, plus the amount; yearly: of 12 months). Never on a pause-fee invoice, never below zero. **Sales Manager** only. A Script Report **Package Prices**: customer, property, Item, price, rate card today, difference, source, reason, set by, review date, discount, next invoice date; filters source, differs, review overdue.
- Check automatically: percent, amount, with referral, yearly, paused, amended invoice (late fee) keeps the same total.
- Check by hand: give 10 percent on a QA subscription with a referral discount, read the next invoice and the report.

### Phase 5: move the live subscriptions

- Build: `services/package_migration.py`, run with `bench execute` as dry run by default. It takes running Subscriptions with a definition package plan and slice or call-out rows. For each it works out, from unsaved invoices built by the real override and hooks, the old and the new: line total, grand and rounded total (yearly: the year), referral amount, birthday discount, visit revenue and visit task list. New shape: the sellable plan at quantity 1 and the add-on rows unchanged. The price is what the old non-add-on rows bill (two-decimal rate times quantity, not `get_packages`, which keeps four decimals). Source is Rate card when it equals today's rate card to the cent, else Custom with reason "Price at migration, differs from the rate card by R x" (Open question 4). The row is valid from the earlier of today and `current_invoice_start`. Skipped and listed as **wait**: a pending plan change, a first-invoice percent not yet used, a rows shape it does not know, no service address. Paused plans move: their fee invoice does not read the price, and the plan is right when it resumes. The save sets `flags.is_plan_change_told` so nobody is told "plan changed". Upcoming visits' `service` moves to the new Item; finished visits and all invoices stay. If **any** compared figure differs for any subscription, apply writes nothing at all. Running it twice does nothing.
- Check automatically: dry run writes nothing; apply gives R0.00 on seeded weekly, biweekly, Premium, minimum-priced, yearly, paused, referral and two-property subscriptions; a forced one-cent difference writes nothing; wait cases untouched; second run is a no-op.
- Check by hand: on `evergro.local` read the dry-run table, note the next invoice of the live dev subscriptions, apply, compare. On production, only on the owner's word: back up, dry run on a restored copy, owner reads the table, apply, check the first invoices.

### Phase 6: price increase

- Build: the minimum visit charges become Items `RULE-MIN-VISIT-WEEKLY` and `-BIWEEKLY` with dated Item Prices (unit Visit, made by the patch; the settings stay as fallback until then). **Price Increase**: percent, effective date (not inside the notice days), scope (all, or Item, frequency, customer group, route zone), include add-ons and minimum, also raise custom prices (off). **Preview**: rate card old and new; each customer old, new, percent, flagged where the percent differs from the one asked; not changed, with the reason. **Submit** writes dated rate card rows and new customer rows valid from the effective date and lists them; old rows keep running until then. **Send notice**: email and WhatsApp by each customer's settings, in the voice of spec 066. **Cancel** before the effective date deletes exactly the listed rows that no invoice used and restores any `valid_upto`; later it is refused. A customer who buys between submit and the effective date is listed by a daily check, since their row is at the old card.
- Check automatically: an 8 percent preview's totals; a date inside 30 days refused; Custom rows untouched by default; the first period starting on or after the date bills the new price and the one before does not; yearly keeps the price until renewal; undo restores.
- Check by hand: run one on dev data, read the preview and the notice text. The owner reads the rendered notice before the first real one.

### Phase 7: legacy and business plans

- Build: a mapping the owner fills in (subscription, sellable Item) for the legacy plans (15 plans with per-customer price lists on 2026-12-02), moved with the phase 5 tool as Custom rows at today's price; `PKG-PROPERTY-...` Items, hand priced only.
- Check automatically: as phase 5. Check by hand: the owner confirms each customer's package and visits a month before the apply.

## Add-ons, discounts and extras in one place

| Kind | How | Change |
| :--- | :--- | :--- |
| Monthly add-on | Its own plan row and invoice line at the generic Item Price | None. Never part of a package price |
| Once-off extra (clean-up) | A Sales Order, no plan | None. Its price is still a share of the weekly Premium month (spec 045) |
| Referral | Subscription `additional_discount_amount`, base = `custom_referral_base` | Same amount as today. Putting the six Items in the referral item group would change it |
| First invoice offer, birthday month | Line discount on the visit part only | Same amount as today to the rounding of one line, tested in phase 1 |
| Offer deal "Free add-on" | A line discount on the add-on's row (sign-up), or a new add-on row (member offer) | A free GreenCare deal at sign-up matches a GreenCare plan line today (`first_invoice_discount.py`, `get_add_on_line`). It now discounts the GreenCare part of the package line, and on a price without GreenCare it goes to a ToDo |
| Yearly | Twin plan, one `discount_amount` (spec 043) | None |
| Pause | The fee line only (spec 061) | None |

## Tests

- Unit: `test_pricing_reader` (phase 0), new `test_package_price`, `test_one_line_invoice`, `test_package_migration`, `test_price_increase`; each fix proved by reverting it.
- Rewrite, as they assume the many-row shape: `test_property_quotation`, `test_quote_choices`, `test_plan_pills`, `test_package_update`, `test_offer_subscription`, `test_offer_sign_up`, `test_offer_flow`, `test_sign_up_payment`, `test_plan_upgrade`, `test_property_plan`, `test_first_invoice_discount`, `test_birthday_month`, `test_referrals`, `test_service_names`, `test_lead_quote`, `test_member_offer_plans`, `test_visit_budget`, `test_visit_tasks`, `test_offer_pricing`, `test_quote_page`, plus `e2e_seed.py` and `plan_utils.py`.
- v16 safe: `IntegrationTestCase`, `order_by` on every ordered read, no commit in a hook.
- `frappe_paystack`: no code change expected. Add one test here that a one-line subscription invoice gets a late fee by amendment with the same total plus the fee.
- Playwright: offer sign-up, quote link accept, upgrade.
- Before phase 1, check Stock Settings **Auto Insert Item Price If Missing** and **Update Existing Price List Rate** are off on dev and production: on, ERPNext may write or change Item Prices from a transaction.
- Docs: `docs/guides/price-packages-and-offer-questions.md`, `quote-from-a-verified-property.md`, new `hand-prices.md` and `raise-prices.md`, `data-model.md`, `ARCHITECTURE.md` tree, light and dark screenshots of each changed screen.

## Out of scope

- A downgrade or customer cancel (spec 065 stands).
- A business rate card, and replacing the Evergro item codes and Standard's formula with a configurable package rules table (design 2i), which a second company would need.
- Changing how per m² add-ons are priced, or moving pavement weed control to another unit (it is retired).
- Rounding prices to whole rands.
- A lawn-only seventh package.
- Changes to `frappe_paystack` or ERPNext.

## Open questions

Each has a recommended default; the spec is written to it.

1. **Two properties on the same package.** The design says one price row per customer and does not handle this: the newest row would price both properties, and two rows on one day are refused by ERPNext. Recommended: price per customer and property (Decision 7). The cost is a few lines of override; a price typed on a Desk Sales Invoice by hand for such a customer can show the other property's list price, so staff check it. The alternative, a price field on the plan row, leaves Item Price unused and is against the owner's decision. **Confirmed by the owner, 2026-12-22.**
2. **The design's claims that the code does not bear out.** (a) It gives the new Items the group `Offer Packages` without saying that the offer page and the plan seeder list every Item of that group (fixed in Decision 4). (b) It does not mention that visit tasks, budgeted hours, the Premium birthday month, the upgrade "top plan" check and the member upgrade read the package Item or the slice rows (fixed in phases 1 and 2; it had upgrade and discounts after new sales). (c) It puts the six Items in the referral item group, which would change referral amounts. (d) It says `package_price.set` writes `reference`, which ERPNext overwrites. (e) It calls the migration a patch with a dry run, which the deploy would run unattended. No owner action.
3. **Referral base and discount base.** Today a referral discounts lawn and paving only, and a free first cut leaves GreenCare out. Recommended: keep both exactly (Decision 10). Widening either is a price change the owner can make later.
4. **Migrated prices that differ from today's rate card.** Marking them Custom locks them and blocks self-upgrade. Recommended: yes, Custom, and the dry run shows how many; the owner may switch any to Rate card in the Package Prices report after the move. **Owner.**
5. **Where the discount is kept.** The owner said "on the Subscription". The two standard fields are taken or zeroed (see Doctypes). Recommended: two own fields. A percent and an amount add up.
6. **Hand price floor approver.** Recommended: Sales Manager (Founder only if the owner wants it). **Owner.**
7. **Notice period.** Recommended: 30 days minimum, a setting. The owner checks the terms and Consumer Protection Act advice before the first increase. **Owner.**
8. **Renaming old package plans in use** to free the names (spec 060 Decision 3 said no). Recommended: yes, a rename changes no money and the customer reads `service_names`, not the plan name. **Owner.**
9. **Customer Item Prices already on production.** Not checked (no production access). Recommended: count read-only before phase 0 deploys. **Owner allows the read.**
10. **A price increase on rate card customers:** work it out again from the new card and the property's drawing, or multiply by the percent? A redrawn lawn would move more than the percent. Recommended: from the new card, using the drawing, with the preview flagging anyone who moves by another percent; staff untick them.
11. **Price increase and Custom prices.** Recommended: not raised unless ticked. **Owner.**
12. **Legacy plans and business customers:** which package each legacy customer is on, and whether business packages wait until phase 7. Recommended: yes, the owner picks after the dry run. The counts differ between sources (`AGENTS.md` 17 recurring, spec 038 and the design 24 subscriptions). **Owner.**

## Progress

- 2026-12-22: Spec written from the approved design and checked against the code. No code.
- 2026-12-22: Owner confirmed a price per customer and property (question 1) and gave the go for phases 0 to 3, on dev only.
- 2026-12-22: Phase 0 done. `pricing.get_selling_price` and the "has any price" check of `get_plan_rate` ignore rows with a customer. Two tests in `test_pricing_reader` fail without the fix (9.99 read for everyone) and pass with it (11 of 11 on `test-portal.local`). Not done: the hand check on `evergro.local` and the read-only count of customer Item Prices on production (question 9).
- 2026-12-22: Phase 1 built and migrated on `test-paystack.local`; both Stock Settings switches are off there. New: `package_options`, `package_price`, `package_option_seed`, the Item Price override, five custom fields, `Offer Package Option`, six Items with monthly and yearly plans. Differences from the plan: GreenCare's Item is kept on the row (`custom_extra_item`); a discount on a package line is scaled to its visit share; an invoice's customer line reads "Premium yard maintenance, weekly". Many rows rounded each half price up (R0.55 to R0.28 a m²), so a 50% off old invoice took up to R9.60 more than one line does. The offer, sign-up and quotes still write the old rows (phase 2). Not done: production check of the two Stock Settings and the hand checks on `evergro.local`.
- 2026-12-22: Review fixes. The 7 tests that failed on `test-paystack.local` read that site's settings, plans or the day of the month; they now set up what they need. A missing price stops the invoice and leaves screens, daily jobs and visit making running. ERPNext has no hook on its two "write the price list rate" switches, so `services/price_guard.py` wraps the function for sold Items and for customers with a price of their own.
- 2026-12-22: Phase 2 built. Quotes, offer sign-up, **Your price**, **Start subscription** and both upgrades make one line. Differences from the plan: an upgrade writes its price from today, not the next period (the new Item is on no current bill); a discount on a package line is of its visit part, two discounts combining before they are scaled; the member upgrade's percent is off what the upgrade adds, as before; a sold Item without a target rate per man-hour takes its package's. Not done: Playwright and the hand checks.
- 2026-12-22: Phase 3 built: **Quick quote** on Lead, Customer and Address, **Set price by hand** and **Return to rate card** on the Subscription, the floor, and refusals of upgrade, member upgrade and **Your price**. Differences from the plan: no new Quotation Item field, the reason in the price parts is what flags a row Custom; the floor is compared with the price less GreenCare; "your price is custom" means the property's newest package price; a sold customer price edited or added in Desk becomes Custom and its parts follow. Not done: the hand check.
- 2026-12-22: Review before the merge. Main was brought in. The schedule filter showed a package twice after a frequency change, each with a part of the visits; it now shows it once with all of them. A sign-up started again bills the price first agreed (test). A visit's service is now the Item sold, not the package. Every test module passed over three test sites; four modules that need the Paystack or Raven records of a site passed on `test-portal.local`. Phases 4 to 7 (discounts, moving old subscriptions, price rises) are not built.
- 2026-12-23: The owner asked for phases 4 to 7 in one go, unmerged; the recommended defaults of the open questions are used.
- 2026-12-23: Phase 4 built: **Agreed discount** on the Subscription, `subscription_discount.apply` as the last Sales Invoice hook, and the report **Package Prices**. Differences from the plan: ERPNext's own percent on a subscription is turned into rands when there is an agreed discount, because it would replace every amount; the discount is one rule in the Subscription's validate, not a permission level, so no standard permission is copied; the report shows plans with a one-line package only. The rate card is now one object (`area_rates.get_card`), so a price increase can price a customer on a card that is not saved.
- 2026-12-23: Phase 5 built: `services/package_migration.py` (`run`, dry run by default) and `services/plan_figures.py`, which reads a plan's invoice, referral amount, visit revenue, visits a month and tasks without saving anything. A dry run really moves each plan inside a savepoint and takes it back, so it tests what the apply does. Difference from the plan: a Premium plan whose next invoice is the birthday month's **waits**, because half of a cents rate rounds on every old row and once on one line, up to R10 apart; a missing price or an already billed day also waits, with the reason.
- 2026-12-23: Phase 6 built: **Price Increase**, its preview (saving a draft), notice, undo and the daily list of late buyers; the minimum for a visit is an Item Price. Differences from the plan: existing rows are not given an end date, because the reader takes the newest start, so undo only deletes; the customer table shows the whole month with add-ons, since those rise too; with a scope the rate card stays; submitting is refused when a figure moved since the preview; one more point than the percent asked is flagged. Found by the tests: Frappe filled `customer_group` from the site's default, which would have limited every increase to one group (renamed `only_customer_group`), and hedge trim is both a slice and an add-on, so it was written twice.
- 2026-12-23: Phase 7 built: six `PKG-PROPERTY-...` Items (patch `seed_property_packages`), marked **Hand priced only** in the option table, so the offer page, the rate card, **Return to rate card** and the birthday month leave them out; the quick quote sells them. Older plans move with the phase 5 tool once the owner fills **Move to package** on the Subscription; always Custom at today's price. The mapping is a field on the Subscription, not a file, so the owner fills it in Desk and it goes away by itself. A plan with other visits a month waits. No customer plan was moved: the owner chooses each package first.
- 2026-12-23: Rehearsed on a copy of production with no real email address or phone number: [assets/070/production-rehearsal.md](assets/070/production-rehearsal.md). It found six faults, all fixed with a test where the fault was in code: the migrate stopped on a missing field; **a plan from before the packages ignored the price that names its customer** (on `main` since phase 0, so do not deploy `main` without this branch or this fix); a black logo on system emails; a second footer on one old template; a price increase that could not be submitted for an item priced per m²; quote descriptions that ran together. 23 of 25 production plans can move at the same price; two that bill every week wait.
- 2026-12-23: The owner chose the package of the oldest plans: Standard, yard or property, at the frequency they have (`package_migration.choose_standard`). The two plans billed every week move too, see [076](076-paid-per-visit-and-winter.md). All 25 production plans move at the same price on the copy.
