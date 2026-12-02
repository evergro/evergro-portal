# Campaign offers and campaign emails

Date: 2026-12-01
Status: **Done (Phase 1).**

## Problem

Evergro has no way to run an offer without a developer: the promo pages (spec 013) read mock data, and Email Campaign emails go out as plain text with nothing that looks like Evergro.

## Goal

Staff set up an offer on an ERPNext **Campaign** in Desk, share `/offer/<page address>`, and send it with an **Email Campaign** in an email that looks premium on a phone, in dark mode, with an unsubscribe link that works.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Doctype (owner, 2026-12-01) | The standard **Campaign**, with custom fields only for what it lacks. This replaces spec 013 Decision 2 (`Promo Campaign`) |
| 2 | Page address | `custom_slug` (**Page address**, unique). Campaign names come from `SAL-CAM-.YYYY.-` on most sites, which is no URL to share. A campaign without one has no page |
| 3 | Page content | `custom_headline`, `custom_offer_text`, `custom_hero_image`, `custom_call_to_action` (button text, "Get my price" when empty). The Campaign `description` stays for staff |
| 4 | Reward (owner) | `custom_reward_type`: Discount %, Fixed price, Free first cut, Referral discount (the Customer group type was removed in spec 025 round 4); `custom_reward_value` for the percentage or the price in rand. The page shows it as a short label. Applying the reward to a quote is the sign-up flow's job (spec 010 Phase 6) |
| 5 | Referral (owner) | `custom_referral_percent` (per active friend) and `custom_referral_cap`, read by the referral flow (spec 010 Phase 6). The portal-wide settings stay as the fallback |
| 6 | Active dates | `custom_start_date` and `custom_end_date`. Campaign has only email schedules. Outside the dates, or with no page address, the page says the offer has ended and offers a call. Empty dates mean always on |
| 7 | The page | `/offer/<slug>` in the Vue app, a guest route in the promo style (dark green hero, yellow accent, the Evergro logo, phone in the header). Data from the guest method `portal.api.promo.get_offer`, rate limited to 30 a minute |
| 8 | Button in Phase 1 | Opens WhatsApp with a message naming the offer (or phones the office when no WhatsApp number is set). The referral flow (spec 010 Phase 6) replaces it with the guided sign-up. Assumed, confirm |
| 9 | Hero image | Only a public file is shown; a private one is left out, because guests cannot open it. Without one the page is a single column with the brand swoosh, so nothing is loaded from outside the site |
| 10 | Campaign emails (owner) | ERPNext renders an Email Campaign's Email Template with only the recipient (Lead, Contact or Email Group) as `doc`, and with restricted globals, so a template cannot read the Campaign. The portal ships **Evergro Campaign Offer**, an Email Template staff copy for each campaign and edit the words and the link in. Assumed, confirm |
| 11 | The email's look | Brand header (logo on green), one headline, one paragraph, one button, a short footer. Tables and inline styles, 600 px wide and fluid below, every background drawn twice (`background` and a `linear-gradient` of the same colour) so Gmail's dark mode keeps it, and the color-scheme metas from the portal's `standard.html` (17c) |
| 12 | Unsubscribe | Frappe's own: ERPNext's `send_mail` passes `unsubscribe_message`, Frappe puts the link at the bottom of `standard.html`, and an unsubscribed Lead, Contact or Email Group Member is skipped by ERPNext and by Frappe's queue. No code |

## Data

Campaign custom fields, all in `data-model.md`: `custom_offer_section`, `custom_slug`, `custom_start_date`, `custom_end_date`, `custom_offer_column`, `custom_headline`, `custom_offer_text`, `custom_hero_image`, `custom_call_to_action`, `custom_reward_section`, `custom_reward_type`, `custom_reward_value`, `custom_reward_customer_group`, `custom_reward_column`, `custom_referral_percent`, `custom_referral_cap`. Email Template fixture **Evergro Campaign Offer**.

## Phases

### Phase 1: the offer page and the email

- Fields (fixtures), `portal/services/offers.py` (`get_offer`), the guest method, `features/offer/OfferView.vue` with `data/useOffer.ts`, the Email Template fixture.
- Check: `test_offers` (active, ended, unknown, private image, labels), Vitest for the reward label, Playwright `offer.spec.ts`. By hand: make a Campaign on `evergro.local`, open `/offer/<slug>` on a phone width and a laptop; render the email to a file.

## Tests

- Backend `portal/tests/test_offers.py`; Vitest `useOffer.test.ts`; Playwright `e2e/offer.spec.ts`.

## Out of scope

- Applying the reward to a quote or invoice (spec 010 Phase 6).
- Per-campaign email content from the Campaign fields (Decision 10).
- Analytics.

## Open questions

- Decisions 8 and 10 are assumptions for the owner to confirm.

## Progress

- 2026-12-01: Spec written and Phase 1 built on `feat/024-campaign-offers`: 16 Campaign fields (fixtures, migrated on `evergro.local` and `test-portal.local`), `portal.services.offers`, guest `portal.api.promo.get_offer`, `/offer/<slug>` (`features/offer/OfferView.vue`, `data/useOffer.ts`), Email Template **Evergro Campaign Offer**. Tests: `test_offers` 5 OK, Vitest 160 OK, typecheck OK, Playwright `offer.spec.ts` 2 passed. Screenshots `offer-phone-light.webp`, `offer-laptop-light.webp`, `offer-ended-phone-light.webp`, `campaign-email-phone-light.webp`. Demo Campaign **Spring special** (`/offer/spring-special`) left on `evergro.local`. The email was rendered through Frappe's `standard.html` with a sample unsubscribe link into `~/.claude/jobs/38349bdf/tmp/campaign-offer-email.html` (not sent); the gradients survive Frappe's CSS inliner (its cssutils warnings about `linear-gradient` and `color-scheme` are noise).
- Changed from the plan: the hero image has no outside fallback (Decision 9). Dark-mode check in the Gmail apps is still open (needs a real send to a staff address).
- 2026-12-01 (owner): `/offer` is the only public route for offers and promotions. The promo steps moved under `/offer/<campaign>/...` and `/promo`, `/start/*` redirect there (spec 013 Progress). The route parameter is now `campaign`.
