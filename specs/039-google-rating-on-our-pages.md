# Google rating on our pages

Date: 2026-12-02
Status: **Phase 1 built with Google mocked; the live rating is Blocked** until Google billing is on (spec 038 Phase 3) and the place ID is set (2026-12-02).

## Problem

A visitor to an offer page has no proof that other people trust Evergro. The owner wants the Google reviews shown on our pages; an iframe of Google itself is not allowed (roadmap, owner decisions 2026-12-01 afternoon).

## Goal

The public landing page and every offer page show Evergro's Google star rating, the number of reviews and up to three recent reviews, with Google's attribution, kept fresh without slowing the page.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Source | Google Places API (New) Place Details with the field mask `rating,userRatingCount,reviews,googleMapsUri`, called by the server with the site's `google_maps_api_key`. The browser never calls Google for this |
| 2 | Which place | `Company.custom_google_place_id` (Data) on the default Company, next to `custom_google_review_url` (spec 006). The review link is a short link, not a place ID, so it cannot be used for the API |
| 3 | Freshness and cost | Fetched once a day by a scheduled job and kept in the Redis cache for 26 hours (Google's terms allow caching this content for up to 30 days). No database record. When the cache is empty or Google fails, the block is not shown, the page still loads, and one Error Log is written per day at most |
| 4 | What is shown | Stars and the rating to one decimal, "{n} Google reviews", up to three reviews of 4 or 5 stars that have text, newest first, each with the author's name and photo as Google returns them, "Posted on Google", and a link to all reviews (`googleMapsUri`). Google requires the attribution; it is kept |
| 5 | Filtering | Showing only 4 and 5 star reviews is a display choice, not a review request filter (Google forbids filtering who is asked, not what a business quotes). The full rating and count are always shown. Assumed, confirm |
| 6 | Where | `/` (Jinja, `www/index.html`), `/offer/<slug>` (under the offer text), and the waitlist screen (spec 027). Not inside the logged-in portal |

## Doctypes

| Doctype | Standard or ours | What it does here | New field or record, and why |
| :--- | :--- | :--- | :--- |
| `Company` | Standard | Holds the place ID | New `custom_google_place_id` (Data) in the **Customer portal** section. Company has no field for it; `custom_google_review_url` is a link for people, not an API ID |

## Data

`Company.custom_google_place_id`. Guest API `portal.api.promo.get_google_rating()` (rate limited, from the cache only). Daily job `portal.services.google_rating.refresh`.

## Phases

### Phase 0: facts

- Find Evergro's place ID (Places Text Search by name, by hand). Check that the key answers Place Details once billing is on (spec 038).

### Phase 1: the rating on the offer page and the landing page

- Build: the field, the job, the cache, the guest method, the block on `/` and `/offer/<slug>`.
- Check automatically: with Google mocked: the job stores the rating; only 4 and 5 star reviews with text, newest three; an empty cache shows nothing and does not fail; a Google error writes one Error Log a day; the guest method never calls Google.
- Check by hand: the real rating on `evergro.local` after billing; screenshots `offer-rating-phone-light.webp`; the staff guide `run-a-campaign-offer.md` says where the place ID goes.

## Tests

`portal/tests/test_google_rating.py`; Playwright `offer.spec.ts` (block shown with a seeded cache).

## Out of scope

- Asking for reviews (the visit's **Rate us** link exists, spec 006; review requests on WhatsApp come with build order 17e).
- Replying to reviews.

## Open questions

1. Decision 5 (only good reviews quoted) is assumed.

## Progress

- 2026-12-02: Spec written from the owner's decision of 2026-12-01 (roadmap: Google reviews on our pages).
- 2026-12-02, Phase 0 **Blocked: Google billing is off on the Maps key's project, so Place Details cannot be called and Evergro's place ID was not looked up.** To unblock: turn billing on (spec 038 Phase 3), find the place ID with Google's Place ID Finder, put it in Desk > **Company** > **Google place ID**, and run `bench --site <site> execute portal.services.google_rating.refresh` once (the daily job does it after).
- 2026-12-02, Phase 1 built: `Company.custom_google_place_id` (fixture), `portal/services/google_rating.py` (daily `refresh`, Places API (New) Place Details with the field mask, Redis cache for 26 hours, only 4 and 5 star reviews with text, newest three), the guest method `get_google_rating` (cache only), the block on `/` (Jinja, rating, count, three reviews, "Posted on Google", link) and a one-line rating on `/offer/<slug>` and the waitlist screen (`GoogleRatingLine.vue`). Changes from the plan: the place ID is the setting that switches it on, no other setting; the offer page and the waitlist show only the stars, rating and count linked to Google, because the offer page never scrolls (spec 025) and three reviews would not fit; "one Error Log a day" is checked against the Error Log table, not a cache key (simpler, and it held in tests). Decisions #122 to #124. Tests: `test_google_rating` (4, Google mocked), Vitest `useGoogleRating.test.ts`, Playwright `offer.spec.ts` (52 passed, one worker, including the new seeded-cache test). Screens: offer page at 414 and 1280 px, landing block at 414 and 1280 px (Chromium). Screenshot `offer-rating-phone-light.webp`; `run-a-campaign-offer.md` says where the place ID goes. Dev keeps a seeded rating in the cache (`e2e_seed.seed_google_rating`, expires in 26 hours; `clear_google_rating` removes it).
