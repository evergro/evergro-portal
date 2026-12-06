# Price page like the quote, moving totals, honest offer progress

Date: 2026-12-05
Status: **Built (all five phases), waiting for the owner's check, including on an iPhone.**

## Problem

The offer's price page looks unlike the quote page and its total is a small line above the button. Totals jump without showing which way they moved, the offer progress bar crawls and miscounts, and once-off quotes promise a cancellation notice that does not apply.

## Goal

A customer sees the end of the offer getting closer, reads the price and total at a glance, and sees every total move up or down when they change something.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Notice row (owner) | **4 weeks' notice to cancel** shows on monthly plan quotes only |
| 2 | Moving totals (owner) | Everywhere in the portal (offer, quote, signed-in screens) where a choice changes a total, the number counts to its new value: green while counting up, red while counting down, then its normal colour. No counting on first show. With `prefers-reduced-motion` it changes at once |
| 3 | Progress (owner) | Counts only the steps before the price, from the steps this visitor really gets, so it moves visibly and is nearly full at the last one. The price page and everything after it has no bar |
| 4 | Price page look (owner) | Like the quote page: dark green header block, light page, white cards. The Essential, Standard and Premium blocks stay, with each price on the left of its block and the recommended one clear |
| 5 | Summary (owner) | Laptop: a sticky summary on the right with the chosen plan, add-ons, discounts, the total and **Continue**. Phone: the total and **Continue** stay at the bottom |
| 6 | Quote link in Desk (owner) | A submitted Quotation has **Copy quote link** under the **Evergro** button group. Staff with read on the quote only; a draft has no button |
| 7 | Accepted quote (assumed, from the owner's "the page should reflect that it's accepted") | Extras that were not added are not shown after accepting, declining or expiry. An accepted monthly quote no longer shows Home's "Your quote is ready" card |
| 8 | Quote sent wording (assumed) | "Accept it to start your plan" only for a monthly plan; a once-off quote says to accept it to book the work |

## Doctypes

None. One staff API returns the existing link.

## Data

None.

## Phases

### Phase 1: notice row and progress

- Build: Decisions 1 and 3.
- Check automatically: Vitest for the step count; Playwright quote and offer specs.

### Phase 2: moving totals

- Build: Decision 2 as one shared component.
- Check automatically: Vitest for direction, final value and reduced motion.

### Phase 3: the price page

- Build: Decisions 4 and 5.
- Check automatically: the offer Playwright specs.
- Check by hand: 414 px (WebKit) and 1280 px, screenshots.

### Phase 4: Copy quote link

- Build: Decision 6.
- Check automatically: backend tests for the link and the refusal of a customer.
- Check by hand: the button on a submitted quote copies a link that opens.

### Phase 5: accepted quote and wording

- Build: Decisions 7 and 8.
- Check automatically: tests for the extras, the Home card of an accepted monthly quote, and both wordings.

## Tests

As in the phases.

## Out of scope

Price calculations, the plans' contents, the question screens' design.

## Open questions

None.

## Progress

- 2026-12-05: Spec written from the owner's requests of 2026-12-05.

- 2026-12-06: Phase 1 built. The bar crawled and miscounted because it split the journey into seven equal stages, three of them after the price, and squeezed every question into one stage: eight questions moved it about 2% each and the details showed half full. It now counts the screens before the price (a campaign with no questions still has the one screen that says so), and the number of questions is kept in the flow state (`questionCount`) by the steps that load the campaign. Assumed: the working-out screen and an **Edit** of the details from Start your plan are after the price, so they have no bar. Browser tests that put their own state into the address page now wait for it to settle first, as that page now saves the question count.
- 2026-12-06: Phase 2 built as `components/MovingAmount.vue` (600 ms). Used by the quote summary, its phone bar and the **Pay** button, the offer's package prices and total, and a property's **Your price** (package prices when the frequency changes, and the Start your plan totals). Assumed: "totals" means money, so the square metres on the measuring toolbar do not count; amounts that no choice changes (payment cards, invoices, popups) are plain text.
- 2026-12-06: Phase 3 built. `PlanView.vue` with `PlanCard`, `PlanAddOns` and `PlanSummary`; the total and **Continue** are one element, placed by CSS (bottom bar under 768 px, in the sticky card above it). Assumed: the working-out screen stays dark like the step before it; the deals moved from the middle of the page into the summary; the once-off amount is shown apart and is not in **Each month**; the total now always shows (before, only when add-ons changed it); under 640 px the header shows the logo icon without the wordmark, which overlapped **Support**; on a phone only the recommended block lists its work, as before. The `-dark` images of this page are the same as the light ones: there is no dark mode. Not checked in WebKit (it does not start here).
- 2026-12-06: Phase 4 built: `portal.api.staff.get_quote_link` and **Evergro** > **Copy quote link**. Assumed: "staff" means the sales roles of the other quote buttons, and any submitted quote has the button, a Lead's too. Checked in Desk on `evergro.local`: the copied link opens.
- 2026-12-06: Phase 5 built. Which extras were added is read from the records, not stored: the quote rows on its Sales Order, and for a monthly plan the items its Subscription bills or its once-off order delivers on the first visit day. Assumed: added extras move under **What is included**; a quote is "monthly" when it has a package line, as elsewhere; the Home card hides a quote with a Subscription (an accepted monthly quote keeps ERPNext's status Open). The PDF still lists every line.
- 2026-12-06: Checks after phase 5: `npm run typecheck` clean, `npm test` 298 passed, the offer and quote Playwright specs 86 passed and 15 skipped, `ruff` clean, semgrep 0 findings, and the backend suite on `test-portal.local` ran 959 tests with 1 error and 1 skip. The error is `test_payments.TestTransactions.test_download_returns_the_invoice_pdf` (wkhtmltopdf), in code this spec does not touch. Not checked: WebKit and a real iPhone.
- 2026-12-06: On a phone the price side column took a third of the width and left a tall empty strip, so below 768 px the price is now a band across the top of each block (price and /month on the left, the select circle on the right) and the details are full width. The laptop layout is unchanged.
