# Sign-up payment choice: on the service day, the month now, or a year at 10% off

Date: 2026-12-03
Status: **In progress.** Needs spec 029 (offer sign-up), 016 and 037 (billing day), 032 (referrals), 033 (birthday month). Owner review 2026-12-03 item 3 and the owner's answers of 2026-12-03 ("Sign-up payment, three choices", "Annual: one invoice a year, 12 x monthly x 0.9, paid now; subscription bills yearly").

## Problem

A new customer who signs up from an offer can only save a card with the R1 card check and be charged on the first visit day. Some customers would rather pay the first month at once, and some would pay a whole year if it costs less; today the office has to do that by hand.

## Goal

On **Start your plan** the visitor picks how to pay, and sees the exact amount of each choice:

- **Pay on the service day**: R1 now to save the card; the month is charged to the saved card on the first visit day (today's flow, spec 029).
- **Pay this month now**: the first month's invoice is made now and paid in the Paystack checkout. The card is saved with recurring consent for the next months.
- **Pay a year upfront**: twelve months at 10% off (a setting), paid now in the Paystack checkout, one invoice a year; the card is charged again after twelve months.

The success screen says what was paid and what happens next.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where the choice is made | On **Start your plan** (the details step of a priced offer), as three big radio cards above **Start my plan**, the first (on the service day) chosen. The choice travels in the sign-up's `selection.payment` (`service_day`, `month`, `year`); anything else is refused |
| 2 | The amounts shown | A new guest method `get_payment_choices(slug, selection)` works them out on the server from the one price path: the lines are `property_quotation.get_drawing_lines` on the areas worked out from the shapes (the same function sign-up calls on the saved Address), the offer's first-invoice percents are `first_invoice_discount.get_offer_percents`, and the discounts are applied with the same line functions the Sales Invoice hooks use, then rounded as ERPNext rounds an invoice. The browser never sends an amount; sign-up works everything out again and the checkout charges the invoice ERPNext made |
| 3 | Pay this month now | The Subscription is the monthly one of spec 029. Straight after it is made, sign-up runs ERPNext's own `Subscription.process` for the first visit day, so ERPNext makes the first invoice now: posting date the first visit day, period the first month, due that day (billing day hook). ERPNext then sees that period as invoiced and makes the next invoice at the next period start, as for any subscription. The new customer goes to the portal's checkout for that invoice (`/portal/account/payments/checkout?invoice=…&first=1`); frappe_paystack saves the card with the recurring consent box for a subscription invoice (its `record_consent`). No R1 card check |
| 4 | Pay a year upfront: how the Subscription bills a year | Yearly **Subscription Plans** beside the monthly ones (same item, same visits a month, Based On Price List, billing interval **Year**, count 1, named "…, paid yearly"), seeded by a patch. The plan rows keep a month's quantity, so the visit budget, the verified-price check, the referral total and the customer's plan list read a month as before; the portal's Subscription class (`EvergroSubscription.get_items_from_plans`, which already reads the price) bills twelve times the row quantity for a yearly plan. ERPNext's own billing interval then makes one invoice a year. Not a Fixed Rate plan (prices live only in the price list) and not a twelve-times row quantity (every reader of a month would be wrong) |
| 5 | The 10% | `Evergro Portal Settings.annual_discount_percent` (Percent, default 10). The Sales Invoice `before_validate` hook `apply_year_discount` (last, after the birthday month) takes it off the total of every yearly invoice as the invoice's standard `discount_amount`, added to the referral amount ERPNext copies from the Subscription. Not a line percent: a line's rate has two decimals, and lines priced in cents a m² lost up to 0.5% (R150 on a R28 000 year in the test). Not the Subscription's `additional_discount_percentage`: the referral sync owns the Subscription's discount amount (spec 010) and ERPNext lets a percent override the amount on the invoice. The setting owns the percent, so a change applies from the next yearly invoice, as a price list change does |
| 6 | Year now | As Decision 3, with the yearly plans: the first invoice is made now for the year that starts on the first visit day, and paid in the checkout. Its total is 12 × the month × (1 − 10%), less the offer's first-month discounts (Decision 8) |
| 7 | Billing day (spec 016, 037) | Unchanged: the first visit day's day of the month is the billing day for all three. Month now: the first invoice is due on the first visit day and is already paid; the next is raised on the next period start and charged on the billing day. Year: the next invoice is raised twelve months after the first visit day and due on the billing day after it. A billing day change moves only the due date, as today |
| 8 | First-invoice discounts (spec 029 D8: reward and deals) | On the service day and Month now: on the first invoice as today (Month now simply makes that invoice earlier). Year: the first invoice covers twelve months, so the offer is one month's worth: each line's amount ÷ 12 × its first-invoice percent, in the same `discount_amount` as the 10%, which is taken off what is left. Year = (12 × month − the offer) × (1 − 10%) |
| 9 | Referral (spec 032) | The friend's reward is a first-invoice discount (Decision 8). The referrer's discount (the Subscription's `additional_discount_amount`, a month's amount) is multiplied by the months a yearly invoice covers, so a referrer who pays yearly gets twelve months of it on the yearly invoice. Paying now makes the friend **Active** as soon as the payment is booked (spec 032: active after paying an invoice) |
| 10 | Birthday month (spec 033) | A yearly invoice always holds the birthday month, so when Premium is eligible at the period start, the visit lines get one month's worth: 50% ÷ 12, combined with the other discounts |
| 11 | Clean-up once-off order (spec 029 D9) | Unchanged for all three: its own Sales Order, invoiced on the first visit day and charged to the saved card. Start your plan shows it apart ("Once-off clean-up R… on your first visit day"), and the amounts now do not include it, so one checkout pays one invoice |
| 12 | Leaving the checkout without paying | The account, the subscription and the invoice stay. **Pay later** opens the success screen, which says the invoice is due on the first visit day and can be paid in the portal; frappe_paystack's overdue rules then apply as to any invoice |
| 13 | Member offer upgrades (spec 033) and other plan changes on a yearly subscription | `offer_subscription.get_plan` picks the plan with the subscription's billing interval, so a yearly subscription only gets yearly plans (ERPNext refuses mixed intervals) |
| 14 | Visit budget (spec 006) | A yearly plan's row is a month's quantity, so a visit's revenue is worked out as for a monthly plan; the check that refused anything but a monthly plan accepts a yearly one |
| 15 | Saving shown for the year | "Save R…": what twelve monthly invoices would cost (the first with the offer's discounts, eleven at the month's price) less the yearly amount, from the same calculation |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| `Subscription` | Standard | Monthly or yearly billing of the plan | None. Its `additional_discount_*` stays the referral's (Decision 5) |
| `Subscription Plan` | Standard | Yearly plans beside the monthly ones | Records: one yearly plan per monthly offer plan (billing interval Year). Plans never hold money; a plan's interval is what makes ERPNext bill yearly |
| `Subscription Plan Detail` | Standard | The plan rows, a month's quantity | None |
| `Sales Invoice` | Standard | The first invoice made now; the 10% as the lines' standard `discount_percentage` | None |
| `Payment Request`, `Payment Entry` | Standard | The checkout and the booked payment, made by frappe_paystack | None |
| `Paystack Payment Log`, `Paystack Customer Authorization` | `frappe_paystack` | The checkout and the card it saves with consent | None; `authorization_code` never read |
| `Evergro Portal Settings` | Ours | The yearly discount | New field `annual_discount_percent` (Percent, 10): no standard setting holds a discount for paying a year ahead; a Pricing Rule is skipped by subscription invoices (spec 010) |

## Data

- `Evergro Portal Settings.annual_discount_percent` (Percent, default 10, in the Payments section).
- Patch `seed_yearly_subscription_plans`: a yearly plan for every monthly offer plan (safe to run twice: a plan of that name is never touched).
- API: guest POST `portal.api.promo.get_payment_choices(slug, selection)` returning `PaymentChoices`; `start_subscription` takes `selection.payment` and answers `payment`, `invoice`, `paidNow` too. Types `PaymentChoice`, `PaymentChoices`, `OfferSignUp` (extended) in `types/index.ts`.

## Phases

### Phase 1: the month now (tracer bullet)

- Build: the setting; `get_payment_choices` (service day and month); `selection.payment` in sign-up; the first invoice made now through `Subscription.process`; the redirect to the checkout with `first=1`; **Start your plan** shows the choices with their amounts; the checkout with `first=1` shows "Your plan is booked. One last step: pay" and goes to the success screen when paid; the success screen says what was paid.
- Check automatically: a month-now sign-up makes one submitted invoice for the first month with the offer's discount, due on the first visit day, whose outstanding equals the shown amount; ERPNext's daily process on the first visit day makes no second invoice and the next one comes at the next period start; a wrong `payment` value is refused; Vitest for the choice labels; Playwright: sign up paying the month, Paystack mocked, to the success screen.
- Check by hand: the whole flow on `evergro.local` at 1280 and 414 px; the invoice in Desk.

### Phase 2: a year upfront

- Build: the yearly plans and their patch, twelve months on a yearly invoice, the 10% hook, the first month's offer on the year, the referral × months, the birthday ÷ 12, `get_plan` by interval, the visit budget check; the third choice on screen with the saving.
- Check automatically: the yearly invoice equals 12 × the month × 0.9 (less one month's offer) and the shown amount; the second yearly invoice has no offer discount and is made a year later; the 10% follows the setting; a yearly subscription's referral discount is twelve months'; a visit on a yearly plan gets the same budget as on the monthly one; Playwright: sign up paying the year.
- Check by hand: the three amounts on screen against the invoice in Desk.

### Phase 3: docs and screens

- Build: `docs/guides/sign-up-from-an-offer.md` (customer) and the staff side, `docs/reference/api.md`, screenshots of Start your plan and the success screen, light and dark.
- Check automatically: the offer sign-up Playwright tests together.
- Check by hand: 1280, 1440 and 414 px screenshots in `~/frappe-bench/.claude/walkthrough/2026-12-03-043/`.

## Tests

`portal/tests/test_sign_up_payment.py` (backend), `features/promo/paymentChoice.test.ts` (Vitest), `frontend/e2e/offer-sign-up.spec.ts` (Playwright, Paystack's window mocked).

## Out of scope

- Refunds or a switch from yearly to monthly in the middle of a year (staff, by hand, with a credit note).
- A yearly choice for an existing customer in the portal (only at sign-up).
- Paying the clean-up now with the plan (it stays on the first visit day, Decision 11).
- Changing frappe_paystack.

## Open questions

None blocking. Assumed (decisions file): Decisions 2, 4, 5 (setting applies to the next yearly invoice), 8 (÷ 12), 9, 10, 11, 12.

## Progress

- 2026-12-03: Spec written.
