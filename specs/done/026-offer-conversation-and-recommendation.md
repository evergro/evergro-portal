# Offer questions as a conversation, and the recommended package

Date: 2026-12-02
Status: **Done** (Phases 0 to 2, 2026-12-02). Follows spec 025 (done). Built on `feat/025-offer-packages-and-questions` (owner: that branch merges when sign-up, spec 029, is done).

## Problem

The offer questions (spec 025 round 3) read like a form, not a chat: "Who shares the garden?" offers "A pool" as an answer, the visitor is asked whether they have garden beds or paving although the map tells us, and every answer carries a hint line that repeats what the price page explains. The plan step marks one card "Recommended for you" but does not say clearly why, so the visitor compares three prices instead of trusting one answer.

## Goal

A visitor answers a short, natural conversation in which each answer already says what it means (an answer like "Always sharp" means we come every week, without a question about frequency). They draw what they have on the map, and what they draw decides whether beds and paving are priced. At the end they see one recommended package with the reasons, in their own words, and the other packages beside it.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | No beds or paving question (owner, 2026-12-02) | The measure step always offers Grass, Paving and Garden beds. Grass is required; paving and beds are priced only when drawn. The questions `beds` and `paving` are removed from both seeded campaigns |
| 2 | Remove the `Ask to measure` effect | Delete before adding: with no question asking to measure, the effect has no use. It leaves the `effect` options, `offer_flow.MEASURES` stays for shape types only, and a patch turns any row still using it into `Nothing` (staff rows included, so a Campaign still saves) |
| 3 | Remove the hint under an answer (owner) | `Campaign Question.answer_hint` is deleted from the doctype and the API. The price page explains what each package does. **Why we ask** stays, under the question, because it explains the question, not the answer |
| 4 | Frequency is implied (owner) | The frequency question becomes "How do you like your lawn between visits?" with **Always sharp** (Set frequency Weekly) and **A little growth is fine** (Set frequency Fortnightly). No answer says "every week" |
| 5 | How many questions | Eight: the round 3 set of ten minus beds and paving. Round 3 asked for discovery questions (spec 025 Decision 25, agreed), so the other eight stay, reworded. Assumed: shorter is better, but the agreed set wins until the owner cuts more |
| 6 | The recommendation | Worked out on the server, from data only: (a) the **floor** is the smallest package whose bundle prices every measure the visitor drew (drawn beds need a package with `SVC-BEDS`, so Standard); (b) each **Suggest package** answer votes and the fullest voted package wins, as today; (c) a voted package is skipped when everything it adds over the smaller package is priced from a measure the visitor did not draw (Standard with no beds costs the same as Essential and gives nothing more); (d) the recommendation is the larger of the floor and the vote. No package or campaign name is in code |
| 7 | The reasons | The `reason` of every answer whose effect points at the recommended package, or at an add-on that is switched on, in question order, plus one line from the floor when it decided ("You drew 80 m² of garden beds, so Standard looks after them."). At most four lines. An answer whose package lost shows no reason |
| 8 | The plan screen | The recommended package is one card with **Recommended for you**, its price and a **Why we recommend it** list inside the card. The other packages sit beside it on a laptop (three columns in price order) and under it on a phone as two smaller cards under **Other packages**. Tapping another card chooses it |
| 9 | Weekly upsell | When the visitor's answer meant fortnightly, the plan shows "Every week for R… a month" with a button **Every week instead** that re-prices on the spot. The old text "Choose weekly on the questions screen" goes |
| 10 | Not drawn warning | "Not drawn: garden beds, so the price may rise" goes. A package lists what it prices: "Lawn 700 m², paving 150 m²". If the visitor did not draw beds, we do not look after beds, so nothing can rise |
| 11 | Seeds | One patch, `rewrite_offer_questions_as_conversation`, replaces the questions of **Spring special** and **Standard prices** only while their question keys are still exactly the round 3 set (so staff edits are never overwritten). Safe to run twice |
| 12 | No VAT wording | The plan step says "Prices are in rand, VAT exclusive", which suggests VAT is added later. Evergro is not VAT registered, so no VAT is ever added: the line becomes "Prices are in rand. No VAT is added." (found in the grill, 2026-12-02) |

### The questions (both seeded campaigns)

One question a screen. The line before it, then the question, then the answers. The reply shows for a moment after an answer. The reason shows on the plan when it applies (Decision 7).

| Key | Line before | Question | Answer (key): reply; effect; reason on the plan |
| :--- | :--- | :--- | :--- |
| `goal` | Let's start with the fun part. | What do you mostly use your garden for? | **The kids play on it** (`kids`): "Lovely. We'll keep it soft and tidy for them."; Nothing. **Having friends over** (`entertain`): "Then it should always be ready for guests."; Suggest Premium; "You have friends over, so Premium keeps the lawn guest-ready." **A thick, green lawn** (`green`): "A good lawn is fed as well as cut."; Suggest Premium; "You want a thick green lawn, so Premium feeds and aerates it." **Just keeping it neat** (`simple`): "Simple is good."; Suggest Essential |
| `today` | Now, how does it get done at the moment? | Who looks after the garden today? | **I do it myself** (`self`): "Then you know the work. We give you your weekends back." **A gardener, when they come** (`gardener`): "We're steady: the same crew on the same day." **Nobody, honestly** (`nobody`): "No judgement. Many of our customers started right here." All Nothing |
| `lastcut` | A little about the lawn itself. | When did it last get a proper cut? | **In the last two weeks** (`recent`): "Good, so it's easy to keep up." **About a month ago** (`month`): "Not too far gone." **Longer than that** (`long`): "Noted. We'll get it back in shape first."; Add add-on `SRV-CLEANUP`; "It's been a while since the last cut, so we start with a once-off clean-up." |
| `bother` | When you look out of the window… | What bothers you most? | **Weeds in the beds** (`bedweeds`): "Thank you. Weeds are the first thing we deal with."; Suggest Standard; "Weeds in the beds bother you, so Standard turns and weeds them." **Weeds through the paving** (`paveweeds`): "We can treat those every month."; Add add-on `SRV-PAVE-WEED-ADDON`; "Weeds come through your paving, so we added monthly pavement weed control." **Patchy, tired grass** (`patchy`): "That's very fixable."; Suggest Premium; "Your lawn looks tired, so Premium feeds and aerates it." **Finding the time** (`time`): "Then leave it with us."; Suggest Essential |
| `home` | A quick one about your home. | Is there a dog or a pool we should plan for? | **A dog (or two)** (`dog`): "Dogs are welcome. We'll scoop before we mow."; Add `SRV-POOP-SCOOP-ADDON`; "You have a dog, so we added the weekly poop scoop." **A pool** (`pool`): "We'll skim it on the same visit."; Add `SRV-POOL-SKIM-ADDON`; "You have a pool, so we added the weekly pool skim." **Both** (`both`): "A full house. We'll do both on the same visit."; Add `SRV-BUNDLE-POOP-POOL-ADDON`; "You have a dog and a pool, so we added the scoop and skim together." **Neither** (`none`): "Quiet and easy."; Nothing |
| `look` | Nearly there. | How do you like your lawn between visits? | **Always sharp** (`sharp`): "Then we come every week."; Set frequency Weekly; "You like it always sharp, so we come every week." **A little growth is fine** (`relaxed`): "Then every second week suits you, and costs less."; Set frequency Fortnightly; "A little growth is fine, so we come every second week." |
| `access` | One practical thing. | How will our team get in? | **The gate is open** (`open`): "Perfect." **It's locked, I'll share the code** (`code`): "Thank you. We'll ask for it after you sign up." **Someone will let you in** (`home`): "Then we'll agree a time with you." **There's a dog in the yard** (`yarddog`): "We'll keep the gate shut behind us." All Nothing |
| `wow` | Last one, just for you. | What would make you smile when you get home? | **Razor-sharp edges** (`edges`): "Every visit ends with the edges. Our favourite part too." Nothing. **A thick, green lawn** (`lawn`): "That's the goal."; Suggest Premium; "A thick green lawn would make you smile, so Premium feeds it." **Beds without a single weed** (`beds`): "We'll go bed by bed."; Suggest Standard; "Weed-free beds would make you smile, so Standard turns and weeds them." **Simply finding it done** (`done`): "That's the whole idea."; Suggest Essential |

"Why we ask" lines stay as in round 3 for the kept questions (`look` takes the old frequency line). The Spring special deal keeps `goal:green` (free GreenCare for the first month). Old answer keys that a deal row names must still exist; the patch checks it and leaves a campaign alone if a deal would break.

## Doctypes

| Doctype | Standard or ours | What it does here | New field or record, and why |
| :--- | :--- | :--- | :--- |
| `Campaign` | Standard (spec 024 fields) | Holds the questions and deals | None |
| `Campaign Question` | Ours, child of Campaign (spec 025) | One row per answer | **Removes** `answer_hint` and the effect `Ask to measure`. No field added |
| `Campaign Deal` | Ours, child (spec 025) | Answer-driven deals | None |
| `Product Bundle` | Standard | Says which services (and so which measures) a package prices, for the floor (Decision 6) | None |
| `Item`, `Item Price` | Standard | Packages, add-ons and slice rates | None |
| `Area Rate Slice` | Ours, child of settings (spec 025) | Says which measure an item is priced from, for the floor | None |

## Data

No new doctype or field. Removed: `Campaign Question.answer_hint` (column left in the table by Frappe; nothing reads it), the `Ask to measure` option. Patch `rewrite_offer_questions_as_conversation` (Decision 11). API: `get_offer_flow` answers lose `hint` and `measure`; `get_offer_quote` gains `recommendation: {packageId, reasons: string[]}` (replacing `recommendedId` and `reasons`) and each package gains `measured: [{measure, label, area}]`. `types/index.ts` changes with it.

## Phases

### Phase 0: facts

- Read on `evergro.local`: the question keys of both seeded campaigns (expected: the ten of round 3), every Campaign row that uses `Ask to measure` or names an answer key in a deal, and where the frontend reads `hint` and `measure`. Record them here.
- Check automatically: none. Check by hand: the list above is in Progress.

### Phase 1: the conversation and the recommendation on the server

- Build: the doctype change, the patch, `offer_flow` without hints and measures, `offer_quote.get_recommendation(packages, areas, effects)` (Decisions 6 and 7), the response shape.
- Check automatically: the patch twice leaves one copy and leaves a staff-edited campaign alone; a Campaign with an `Ask to measure` row saves after the patch; beds drawn and every answer Essential gives Standard with the beds reason first; no beds and "Weeds in the beds" gives Essential (the vote is skipped, Decision 6c) and no reason for it; "A thick, green lawn" gives Premium with its reason; the reasons are in question order and at most four; a paving weeds answer adds the add-on and its reason; `hint` is in no response.
- Check by hand: `bench --site evergro.local execute` the quote for two answer sets and read the reasons.

### Phase 2: the screens

- Build: `QuestionsView` without hints; the measure step's palette always shows the three types with one line ("Draw your lawn. Add paving and garden beds if you want us to look after them."); `PlanView` with the recommended card and its reasons, the other packages beside or under it (Decision 8), the measured list per package, **Every week instead** (Decision 9).
- Check automatically: Vitest for the card order on a phone and a laptop and the weekly switch; Playwright through the Spring special: draw grass and beds, answer "Always sharp", see Standard recommended with the beds reason, switch to Premium, continue.
- Check by hand: WebKit at 414 px and a laptop; screenshots `offer-questions-phone-light.webp`, `offer-plan-recommended-phone-light.webp`, `offer-plan-recommended-laptop-light.webp` in `docs/images/guides/`; update `docs/guides/price-packages-and-offer-questions.md` (the effect list and the questions).

## Tests

`portal/tests/test_offer_flow.py`, `test_offer_api.py` (recommendation cases), Vitest next to `PlanView`, `frontend/e2e/offer-flow.spec.ts`.

## Out of scope

- Free text answers, branching questions (an answer that skips another question), a question editor outside Desk.
- Changing the packages or prices.

## Open questions

None blocking. Decision 5 (eight questions) is assumed.

## Progress

- 2026-12-02: Spec written from the owner's notes of 2026-12-02 (item 6).
- 2026-12-02, Phase 0 (facts on `evergro.local`): **Spring special** and **Standard prices** both have exactly the round 3 keys in order: `goal`, `today`, `lastcut`, `bother`, `home`, `beds`, `paving`, `frequency`, `access`, `wow`. Rows with `Ask to measure`: four, `beds:yes` and `paving:yes` on each of the two campaigns. Deals naming an answer: one, Spring special's **Free add-on** `SVC-GREENCARE-SM` on `goal:green` (the new set keeps `goal:green`). The e2e campaigns (`E2E offer` with `goal`, `dog`; members and hero offers with none) have no `Ask to measure` row and no answer-bound deal. The frontend reads `hint` in `QuestionsView.vue` (the line under an answer) and `measure` in `useOfferFlow.getMeasureTypes` (the measure step's palette); `recommendedId` and `reasons` in `PlanView.vue`; `DetailsView.vue` sends `frequency` from `answers.frequency`, a key the new set no longer has.
- 2026-12-02, Phase 1 (server): `Campaign Question` lost `answer_hint` and the `Ask to measure` option. The seeded conversation moved out of `offer_catalogue.py` (it was 658 lines) into `portal/services/offer_questions.py`, which owns the eight questions, the seed and the check that an untouched earlier set (the first six keys or the round 3 ten) may be rewritten and that no deal would point at a missing answer. Patch `rewrite_offer_questions_as_conversation` turns every `Ask to measure` row into `Nothing` with SQL (a Select outside its options cannot be saved by the ORM) and reseeds both campaigns. `offer_flow.get_effects` returns each chosen answer with its effect and reason in question order instead of a flat reason list; `offer_flow.MEASURES` was deleted, not kept, because nothing read it. `offer_quote.get_recommendation` (Decisions 6 and 7) works out the floor from each package's priced measures, skips a vote whose package adds only items priced from undrawn measures (read from the bundles and the slice table), and adds `Set frequency` reasons as well as package and add-on reasons (the question table gives the frequency answers reasons, Decision 7 did not name them). Changed from the plan: `get_offer_quote` takes an optional `frequency` for **Every week instead** (Decision 9 needs a re-price, and the answers cannot express "weekly after all"); a chosen frequency drops the answer's frequency reason. `measured` was not added to the packages: `measures` already holds each priced area and the plan lists those above 0 m² (delete before adding). The frontend got only what keeps it compiling and working: types and `keys.json`, no hint line, all three shape types on the measure step, `recommendation` on the plan, "No VAT is added", and `frequency: null` from the details step. Tests: `test_offer_flow` (16) and `test_offer_api` (33) pass on `test-portal.local`, with `test_offers`, `test_offer_pricing`, `test_walkthrough_seed` and `test_member_offers`. By hand on `evergro.local` after migrate: Spring special has the eight keys; `goal:simple, look:relaxed` with 80 m² of beds gives Standard with "You drew 80 m² of garden beds, so Standard looks after them." then the fortnightly reason; `goal:green, home:dog, look:sharp, bother:paveweeds` gives Premium with four reasons in question order.
- 2026-12-02, Phase 2 (screens): `QuestionsView` has no hint line, and a new answer clears a frequency chosen on the plan. The measure step lost its `types` prop (the toolbar's default is all three) and shows "Draw your lawn. Add paving and garden beds if you want us to look after them." on the map until the first shape starts. `PlanView` now heads with "We recommend {package}.", shows the recommended card with **Recommended for you**, its price, the areas it prices ("Lawn 700 m², paving 150 m²") and **Why we recommend it** inside; one list of cards with a CSS order (`features/promo/plan.ts`) puts them in price order in three columns on a laptop and the recommended one first, full width, with two smaller cards under **Other packages** on a phone. **Every week instead** re-prices through the new `frequency` argument; the "Not drawn" warning is gone. Found and fixed while checking: the plan used to appear before its minimum loading time ended and then switch the chosen card under the eye; it now shows only once a package is chosen. Tests: Vitest `plan.test.ts` (card order, measured text), all 181 Vitest pass, typecheck passes; Playwright `offer-flow.spec.ts` (4 pass) with a new campaign `e2e-conversation` seeded with the conversation: answers ending in **Always sharp**, grass and beds drawn, Standard recommended with the beds reason first, Premium chosen, details reached; and a fortnightly visitor choosing **Every week instead**. Checked by hand in Chromium at 1280 and 414 px on the Spring special (WebKit cannot start on this server; the owner should open the questions and the plan on the iPhone). Screenshots: decision 52 of 2026-12-02 (names kept for the questions, `offer-plan-recommended-*` for the plan), light and dark. Seen but not changed: the clean-up add-on reads "R650 a month" although it is once-off (spec 028/029 price reader), and two answers can give near-identical Premium reasons ("thick green lawn" and "looks tired"); both are the owner's wording.
