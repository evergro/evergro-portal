# Offer sign-up: account, subscription and the R1 card check

Date: 2026-12-02
Status: **In progress** (Phases 0 and 1 done). Replaces spec 013 Phases 5 to 7 and spec 025 Phase 6. Needs spec 028 (the subscription engine) and spec 027 Phase 1 (the Address made for every request). The owner merges `feat/025-offer-packages-and-questions` when this spec is done (order.md, 2026-12-02).

## Problem

A visitor who likes their price on `/offer/<campaign>` can only leave a lead: the office then phones, types the customer, the plan and the invoice by hand. The goal of the portal is that a customer does this themselves.

## Goal

A visitor inside a zone who has a price chooses a package, gives their details and a password, and ends logged in to the portal with a customer account, a subscription that starts on their zone's next open day, their card saved with consent for R1, and the offer's reward on their first invoice. A size we cannot price still ends as a quote request for the office.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Account straight away (025 open question 5, decided for the owner) | Yes, for a priced outcome. The goal is self-service without phoning the office, and the price comes from the same list staff use. A **quote** outcome (no price for a slice, an area over the limit) stays a CRM Lead with its Address, for the office (spec 028 Phase 1). A waitlist stays spec 027 |
| 2 | One call, one transaction | `portal.api.promo.start_subscription(slug, details, selection)` (guest, POST, rate limited 3 in 5 minutes by IP). It works the price out again on the server and makes, in one transaction: the **Customer** (Residential, named by spec 022), the **Contact** (email, mobile, primary), the **Address** (the request's Address from spec 027, now linked to the Customer too; else made), the **User** (Website User, role Customer, the visitor's password, Contact linked), the **Portal User** row, the **Subscription** through spec 028's service, the billing day, the terms record, the referral (spec 032) and the reward (Decision 8). Any failure rolls all of it back |
| 3 | Duplicate email | Refused with one message for every case: "We could not create an account with this email. If you already have one, please log in." It never says whether the email exists. A CRM Lead with the same phone or email is reused and set **Converted** |
| 4 | Password | Typed once on the details step, sent once over HTTPS in the call, checked with Frappe's password strength rules, never stored in the browser (013 Decision 9) |
| 5 | Logged in at once | After the commit the call logs the new user in (`login_manager.login_as`), so the card step runs as the customer and nothing needs an email first. Frappe's welcome email is not sent; the portal shows the next steps |
| 6 | Start date and billing day | The subscription starts on the zone's next open day at least `first_visit_lead_days` (spec 028) from today (spec 021 `get_next_open_day`). The visitor sees that date and may pick a later open day (the next four). The customer's billing day (spec 016) is that date's day of the month (29 to 31 stored as 31). This replaces 013 Decisions 12 to 14 (first invoice by hand): ERPNext raises the first invoice on the start date, due that day, and `frappe_paystack` charges the saved card on the due date |
| 7 | The R1 card check | The portal's card page (spec 009, `frappe_paystack` checkout with the recurring consent box) opens next. The R1 comes off the first invoice (spec 009 Decision 4, advances allocated automatically). If the visitor leaves without a card, the account and subscription stay, Home's guide shows **Add your card**, and the first invoice goes out with a pay link as for any customer |
| 8 | The reward and the deals on the first invoice | A new field `Subscription Plan Detail.custom_first_invoice_discount_percent` (Percent). Sign-up sets it on the rows it applies to; the Sales Invoice `before_validate` hook (next to the billing day hook) copies it to the matching invoice lines' standard `discount_percentage` for the first invoice made from that subscription, and clears it once that invoice is saved. **Free first cut**: 100 ÷ visits a month on the visit lines (25% weekly, 50% fortnightly). **Discount %**: that percent on the visit lines. **Fixed price**: the percent that brings the first month's visit lines to that price. **Free add-on** deal: 100% on that add-on's row. **Percent off first month** deal: on every row. A **Coupon Code** deal is not applied to a subscription (ERPNext applies coupons through Pricing Rules, which subscription invoices skip): it is written on the note and a ToDo asks the agent to apply it |
| 9 | Clean-up first (once-off add-ons) | A once-off add-on (`SRV-CLEANUP`) cannot sit on a monthly subscription. Sign-up makes a standard **Sales Order** with the delivery date of the first visit. A daily job makes and submits its Sales Invoice on the delivery date, due that day, so the card is charged with the first visit (013 Decision 12 and 14) |
| 10 | A drawing staff have not checked | The subscription is made on the visitor's drawing. Spec 028 Decision 13 asks staff to verify it. When staff tick **Verified by staff** on an Address whose subscription has not started, the price is worked out again: within 10% of the signed price nothing changes (the customer keeps the price they accepted); more than 10% either way makes a ToDo "Phone {customer}: verified price R…, signed up at R…" for the agent, who agrees it with the customer and changes the quantities on the Subscription by hand |
| 11 | Terms | The Customer gets a standard **Comment** "Terms accepted: {version}" with the date and the full wording (as the lead note of spec 025 Decision 24), and the CRM Lead keeps its note. The seeded draft terms say "The invoice is due on the 1st of the month", which is wrong since billing days (spec 016) and Decision 6: a patch changes the seeded text to "Your invoice is due on your billing day each month: the same day of the month as your first visit, which you can change in the portal" only while the Campaign's terms are still the seeded text |
| 12 | Birthday | Optional, on the details step, stored on `User.birth_date` only (spec 025 Decision 17), for the Premium benefit of spec 033 |
| 13 | Customer group and territory | Customer Group **Residential** (production's group for homes; dev has none, so the Phase 1 patch makes it when missing, under All Customer Groups). Territory: the default. A Commercial client is not signed up online (roadmap: commercial EFT on contract) |

## Doctypes

| Doctype | Standard or ours | What it does here | New field or record, and why |
| :--- | :--- | :--- | :--- |
| `Customer`, `Contact`, `Address`, `Dynamic Link` | Standard | The new customer and their property | None |
| `User`, `Portal User` | Standard | The login, linked to the customer | None |
| `CRM Lead`, `FCRM Note` | Standard (Frappe CRM) | Reused and set Converted; the story | None |
| `Subscription`, `Subscription Plan`, `Subscription Plan Detail` | Standard | The plan, made by spec 028's service | New field `Subscription Plan Detail.custom_first_invoice_discount_percent` (Percent): the subscription's own discounts are for the whole subscription and are owned by the referral sync (spec 010 Decision 8), Pricing Rules and Coupon Codes are not applied to subscription invoices (spec 010), and a plan row has no start date or discount of its own |
| `Sales Invoice` | Standard | The first invoice takes the line discount (standard `discount_percentage`) | None |
| `Sales Order` | Standard | A once-off clean-up before the first visit | None |
| `Comment` | Standard | Terms accepted on the Customer | None |
| `Campaign`, `Campaign Deal` | Standard and ours | The reward and the deals | None |
| `Paystack Customer Authorization` | `frappe_paystack` | The saved card (read for **Add your card**) | None; never read `authorization_code` |
| `Route Zone` | Ours | The open days offered | None |
| `ToDo` | Standard | Coupon to apply, price changed after verifying | None |

## Data

- `Subscription Plan Detail.custom_first_invoice_discount_percent` (Percent, 0 to 100, hidden in the grid unless set).
- Patch `fix_offer_terms_billing_day` (Decision 11; safe to run twice).
- API: guest `get_open_days(slug, pin)` (the next five zone days), guest `start_subscription(slug, details, selection)` returning `{redirect: "/portal/account/payments/card?first=1"}`. `types/index.ts`: `OfferSignUp`, `OpenDay`.

## Phases

### Phase 0: facts

- On `evergro.local`: `login_as` inside a guest request sets the session cookie for the next request; the card page works for a customer made seconds ago; the order of the billing day hook and a second `before_validate` hook on Sales Invoice; a subscription that starts today raises its invoice today and `frappe_paystack` (spec 005) charges it on that due date; what happens to a Sales Order line `discount_percentage` path (none needed: invoices only).
- Check by hand: the answers are in Progress.

### Phase 1: everything made in one call (tracer bullet, no card yet)

- Build: `start_subscription` and `get_open_days`, the service that makes the records (Decision 2), duplicate handling, login.
- Check automatically: a full sign-up makes one of each record with the right links and the customer named by the code; the subscription equals the price on the plan step; a forced error after the User leaves nothing behind; a duplicate email gets the neutral message and makes nothing; a weak password is refused; a quote or waitlist pin is refused; an existing CRM Lead is Converted, not doubled; the start date is a zone day after the lead days; the fourth call in five minutes is refused.
- Check by hand: curl as a guest on `evergro.local`, then log in as the new customer and see Home, Schedule (after **Create visits now**) and the property with its drawing.

### Phase 2: the screens and the card

- Build: the details step with password, birthday and the first-visit day choice; **Start my plan** calls the API; the card page with `?first=1` returns to a success screen (`DoneView` with real data: first visit date, monthly price, what happens next); Home's guide shows **Add your card** while there is none.
- Check automatically: Vitest for the details form rules; Playwright as a guest through the Spring special to the card page, with the Paystack page mocked as the payments tests do, then the success screen.
- Check by hand: WebKit at 414 px and a laptop; screenshots `offer-details-phone-light.webp`, `offer-success-phone-light.webp`.

### Phase 3: the reward, the deals and the clean-up

- Build: the custom field, the Sales Invoice hook, each reward and deal (Decision 8), the Sales Order and its daily invoice job (Decision 9), the coupon ToDo.
- Check automatically: free first cut weekly takes 25% off the visit lines of the first invoice only; the second invoice is full price; a free add-on is free once; the referral discount (spec 010) still sits on the subscription and both apply; a clean-up Sales Order gets one invoice on its delivery date and none twice; a coupon deal makes one ToDo.
- Check by hand: sign up with the Spring special, raise the first invoice by hand with the subscription's **Create invoice**, read the discount.

### Phase 4: after staff verify, terms, hardening and docs

- Build: Decision 10, the terms patch, input length limits and plain error messages on every guest method, the guide `docs/guides/sign-up-from-an-offer.md` (customer) and the staff side in `quote-from-a-verified-property.md`.
- Check automatically: a verified area within 10% changes nothing; outside it makes one ToDo with both prices; the terms patch changes only the seeded text; over-long fields are refused with a plain message; nothing personal is in the Error Log.
- Check by hand: the whole flow once more on a phone.

## Tests

`portal/tests/test_offer_sign_up.py`, `test_first_invoice_discount.py`, `test_once_off_order.py`; Vitest for the details form; `frontend/e2e/offer-sign-up.spec.ts`.

## Out of scope

- Commercial sign-up, several properties in one sign-up, a sign-up without a card on file for good (the pay link covers it).
- Removing the `frappe_paystack` page `/promo/summer-special` (a `frappe_paystack` change; it should redirect to `/offer/standard`).

## Open questions

None blocking. Assumed: Decisions 1, 6 (billing day = first visit day), 8 (how each reward is applied), 9 and 10 (10%).

## Progress

- 2026-12-02: Spec written. Takes over spec 013 Phases 5 to 7 and spec 025 Phase 6.
- 2026-12-02: **Phase 0 done (facts on `evergro.local`).** (1) `login_manager.login_as(user)` inside a guest POST sets the `sid` and `user_id` cookies, and the next request with them is the new user (curl: `get_logged_user`, then `get_home` with the first visit). Frappe's `set_user_info` adds `home_page` and `full_name` to the response; `message` stays the method's answer. (2) Frappe runs one app's `doc_events` methods in list order, so a second `before_validate` on Sales Invoice runs after the billing day hook when it is second in the list. (3) A subscription that starts today: ERPNext's daily `process_all` makes its invoice when the posting date equals `current_invoice_start` (`can_generate_new_invoice`), the billing day hook makes it due that day, and `frappe_paystack.utils.subscription.collect_subscription_payments` (cron 12:00) charges subscription invoices due today. (4) An invoice without `subscription` (the clean-up's, Decision 9) is not in that queue: `frappe_paystack`'s overdue collection (its spec 007) emails a card notice the day after the due date and charges on a later run, so a clean-up is charged a day or two after the visit, not on the day (decisions #75). (5) No Sales Order discount is needed: only invoices take the first-invoice discount. (6) The card page for a customer made seconds ago: checked in Phase 2. The Paystack gateway account on dev is now `Paystack - E` (no longer the group account of the memory note).
- 2026-12-02: **Phase 1 done.** `portal.services.offer_sign_up` (`start_subscription`, `get_open_days`) behind the guest methods `portal.api.promo.start_subscription` (POST, 3 in 5 minutes by IP; logs the new user in after every record is made) and `get_open_days` (POST like `check_service_area`, 5 days: the first and the next four). The service checks everything first (consent, details, password size and Frappe's strength rules, terms version, the pin's zone, the price worked out again with the package priced and not a quote, add-ons that have a price, the day one of the open days, a new person), then in one savepoint: the CRM Lead (found or made) and its terms and offer notes, the Address (spec 027 `save_property`), the Customer and Contact (spec 028 `make_customer_from_lead`, now with `ignore_permissions` for the guest path), the email on the Contact, the User (Website User, role Customer, `birth_date`, password, no welcome email), the Portal User row and `Contact.user`, the Subscription (spec 028 `make_subscription` with `property_quotation.get_drawing_lines`), the billing day and the terms Comment. Any error rolls back to the savepoint. Types `OpenDay` and `OfferSignUp`; `docs/reference/api.md`. Tests: `test_offer_sign_up.py` (17) pass, with `test_property_quotation`, `test_offer_subscription`, `test_property_plan`, `test_offer_api`, `test_offer_waitlist`. By hand: curl as a guest on `evergro.local` (Spring special, Standard weekly with the poop scoop, first visit 15 December) answered `perMonth` R1,928.40 and the card page; the same cookie jar is the new customer and `get_home` shows the 15 December visit. Changed from the plan: `get_lines` keeps the verified check and calls the new `get_drawing_lines`, the one price path, which sign-up calls on the visitor's unchecked drawing (decisions #69); a phone on a customer's contact or a converted lead also gets the neutral message (decisions #70); a logged-in person is refused (decisions #71); the User's mobile is set only when no other login has it (decisions #72); the answer also carries what the success screen shows (decisions #73). The referral (spec 032) and the reward (Phase 3) are not in this phase.
