# Member offers on the plan, and the Premium birthday month

Date: 2026-12-02
Status: **Done** (Phases 0 to 3, 2026-12-02). Answers spec 025 open questions 8 and 9. Needs spec 028 (plans from the price list) and spec 029 Phase 3 (the first-invoice discount field and hook).

## Problem

An existing client who accepts a member offer on Home (spec 025 Decision 22) only creates a ToDo; the agent adds the deal by hand, so the offer is slow and easy to forget. Premium promises 50% off the birthday month after 6 consecutive months of service, but nothing applies it.

## Goal

Accepting a member offer changes the customer's plan by itself and shows them what changed. A Premium customer's birthday-month invoice is half price on the package lines without anyone typing it, and the customer sees it coming on Home.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | What a member deal can do (025 open question 9, decided for the owner) | Two kinds, from the existing `Campaign Deal` types: **Free add-on** (the deal's `item`) adds that add-on to the plan, first month free; **Percent off first month** with a `package` set upgrades to that package (e.g. Standard to Premium), with the percent off the first month of the new lines. Any other deal type on an Existing clients Campaign is refused on save with a message, so staff cannot publish an offer that only makes a ToDo |
| 2 | Which plan | The customer's live subscription for the property shown in the popup. With several properties the popup asks which one; with one, it is that one. A subscription made before spec 028 (production's Fixed Rate plans) can take an add-on but not a package upgrade: the popup does not offer the upgrade there, and the agent gets a ToDo instead (the customer moves to area prices at the next price date, roadmap 7.3) |
| 3 | How the plan changes | Add the add-on's Subscription Plan (spec 028 Decision 9) as a new row, or replace the package line and add the missing slice and GreenCare rows from the verified Address (spec 028 engine). The new rows carry `custom_first_invoice_discount_percent` (spec 029) for the deal. ERPNext invoices every plan row each period, so the change counts from the next invoice; nothing is pro-rated |
| 4 | Undo | None in the portal. The popup shows the new monthly price and asks **Yes, add it** first. The agent can remove the row in Desk |
| 5 | Record | The per-user choice stays (spec 025 Decision 22). A standard **Comment** on the Subscription says what was added, from which Campaign, at what price, and when |
| 6 | Birthday month (025 open question 8, decided for the owner) | Not `additional_discount_amount` (owned by the referral sync, spec 010 Decision 8) and not a Pricing Rule (subscription invoices skip them). The Sales Invoice `before_validate` hook of spec 029 also sets `discount_percentage` 50 on the package's visit lines (the lines in **Maintenance Services** plus beds) of the invoice whose period starts in the month of the customer's birthday, when all hold: the subscription has the `PKG-PREMIUM` line; its `start_date` is at least 6 months before that period; no invoice of it was more than 14 days overdue in those 6 months (14 days is the pause rule, `frappe_paystack` spec 008); a portal User of the customer has a `birth_date`. GreenCare and add-ons are not discounted |
| 7 | Whose birthday | The first portal User of the customer (`Customer.portal_users`, first row) with a birthday. One customer has one birthday month |
| 8 | Show it | Home shows a small card in the month before: "Happy birthday month ahead. Your {month} invoice is 50% off." and nothing when not eligible. The invoice line shows the standard discount |
| 9 | Referral and birthday together | Both apply: the line discount first (ERPNext item discount), then the subscription's additional discount on the rest. Assumed fair; the owner may cap it |

## Doctypes

| Doctype | Standard or ours | What it does here | New field or record, and why |
| :--- | :--- | :--- | :--- |
| `Campaign`, `Campaign Deal` | Standard and ours (spec 024, 025) | The member offer and its deal | None. Validation for Existing clients Campaigns |
| `Subscription`, `Subscription Plan Detail`, `Subscription Plan` | Standard | The plan that changes | None new (uses spec 029's `custom_first_invoice_discount_percent`) |
| `Sales Invoice`, `Sales Invoice Item` | Standard | The birthday discount on the lines | None (standard `discount_percentage`) |
| `User` | Standard | `birth_date` (spec 007) | None |
| `Comment` | Standard | What a member offer changed | None |
| `ToDo` | Standard | An upgrade on an old plan | None |

## Data

No new field. API: `respond_to_member_offer` (spec 025) gains `property_id` and returns the changed plan; new `get_member_offer_preview(campaign, property_id)` returning the new monthly price. `HomeData` gains `birthdayMonth: {month, percent} | null`.

## Phases

### Phase 0: facts

- On `evergro.local`: the member offer popup and its API as built; whether ERPNext lets a row be added to the plans of an Active Subscription after its first invoice (and whether it pro-rates); the order of item discount and additional discount on a subscription invoice.

### Phase 1: a free add-on from a member offer

- Build: the validation on save, the preview, accepting adds the add-on row with the first-invoice discount, the Comment.
- Check automatically: accepting adds one row and a second accept adds nothing; the next invoice has the add-on free and the one after at full price; a deal type that is not allowed cannot be saved on an Existing clients Campaign; another customer's property is refused.
- Check by hand: as the demo customer, accept the E2E members offer at 414 px; read the subscription and the next invoice.

### Phase 2: a package upgrade

- Build: Decision 1's upgrade on a sliced subscription, the ToDo on an old plan.
- Check automatically: Standard to Premium adds GreenCare for the lawn size and the PKG line changes; the percent applies once; on a Fixed Rate plan the popup offers no upgrade and a ToDo is made if forced through the API.

### Phase 3: the birthday month

- Build: Decision 6 to 9 in the invoice hook, the Home card.
- Check automatically: a Premium subscription of 7 months with no late invoice gets 50% on the visit lines of the birthday-month invoice only; 5 months gets none; a 20-day overdue invoice in the window gets none; Standard gets none; no birthday gets none; GreenCare is not discounted; with a referral discount both apply; the Home card shows only in the month before.
- Check by hand: set the demo customer's birthday to next month, make their Premium subscription old enough, raise the invoice; screenshot `home-birthday-phone-light.webp`; update `docs/guides/see-whats-next-on-home.md` and the staff guide on prices.

## Tests

`portal/tests/test_member_offer_plans.py`, `test_birthday_month.py`; Vitest for the Home card; Playwright `member-offer.spec.ts` (extended).

## Out of scope

- Member offers that change frequency or start a second property (spec 028 Phase 3 covers a new property).
- A birthday message or email.

## Open questions

None blocking. Decisions 1, 6, 7 and 9 are assumed for the owner.

## Progress

- 2026-12-02: Spec written.
- 2026-12-02: Phase 0 facts (dev, ERPNext v15). The popup and `respond_to_member_offer` made only a ToDo, and the popup was an empty dialog since frappe-ui 1.2 (fixed, decisions #99). ERPNext lets plan rows be added to and removed from an Active Subscription (its `validate` checks only the billing cycle, the end date and the currency); `get_items_from_plans` bills every row for the whole period, and Subscription Settings `prorate` only scales by the period, so a new row counts in full from the next invoice. Item discounts come first in ERPNext's totals, then the subscription's `additional_discount_percentage` on the net total.
- 2026-12-02: Phases 1 and 2 built. `services/member_offer_plans.py`: `validate_member_deals` (Campaign validate), `get_preview`, `apply_offer` (rows added with `custom_first_invoice_discount_percent`, rows removed for an upgrade, a Comment on the Subscription, a ToDo for an upgrade on an old plan or an unverified drawing). API: `get_member_offer_preview(campaign, property_id)`; `respond_to_member_offer` takes `property_id` and returns the preview; `MemberOffer` gains `properties`. The popup has a second screen (property, new price, Yes, add it) and a Done screen. Changed from the plan: an unverified drawing is treated as an old plan (decisions #96); an offer without deals keeps the ToDo (#95). Tests: `test_member_offer_plans.py` (6), `test_member_offers.py` (9), Playwright `member-offer.spec.ts` (new file, the spec named it as existing).
- 2026-12-02: Phase 3 built. `services/birthday_month.py` in the Sales Invoice `before_validate` hook after the first-invoice discounts; `HomeData.birthdayMonth`; `BirthdayMonthCard.vue` on Home. Changed from the plan: the late rule reads `frappe_paystack`'s pause days (decisions #100), the call-out top-up counts as a visit line (#101), discounts on one line combine (#102). Tests: `test_birthday_month.py` (8: seven months, five months, overdue past the pause days, Standard, no birthday, with a referral discount, with a first-invoice discount, the Home card only the month before), Vitest `BirthdayMonthCard.test.ts`, Playwright `birthday-month.spec.ts` (also takes `home-birthday-phone-light.webp`). Docs: `see-whats-next-on-home.md`, `run-a-campaign-offer.md`, `price-packages-and-offer-questions.md`. The app has no dark theme on Home, so no dark screenshot.
