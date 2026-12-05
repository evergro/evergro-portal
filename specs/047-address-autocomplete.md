# Street address autocomplete

Date: 2026-12-05
Status: **In progress** on `feat/047-address-autocomplete`.

## Problem

On the offer's address step (`/offer/<campaign>/address`) a visitor types four fields by hand: street, suburb, city and a 4 digit postal code. On a phone that is slow, and many people do not know their postal code, so they stop or type a wrong one.

## Goal

A visitor types a few letters of their street address and sees South African suggestions under the field. One tap fills Street address, Suburb, City and Postal code. Every field stays editable, the postal code is still checked, and when Google is not available the fields work exactly as before, with no error on screen.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Which Google search | The `PlaceSearch` of spec 030 (`frontend/src/services/measure/places.ts`, Places API (New) `AutocompleteSuggestion`, restricted to `za`) gains `getAddress(suggestion)`, which fetches the place's `addressComponents` and `location`. Google loads through the one `loadGoogleMaps` loader with the guest key (`get_offer_map_key`); no second loader, no new key |
| 2 | How the parts are read | A pure function `getAddressParts(components)` in `services/measure/address.ts`. Street: `street_number` and `route` ("14 Watervalspruit Street"), or the suggestion's first line when the place has no route. Suburb: `sublocality_level_1`, then `sublocality`, then `neighborhood`. City: `locality`, then `postal_town`, then `administrative_area_level_2`. Postal code: `postal_code` only when it is 4 digits |
| 3 | What a pick replaces | All four fields. A part Google does not have is left empty, so the visitor types it; keeping the earlier value could keep the suburb or postal code of another address. The fields stay plain inputs and can be changed after the pick |
| 4 | When Google loads | On the first focus of Street address, not when the page opens. A visitor who uses the browser's own autofill never loads Google on this step. The measure step reuses the loaded script |
| 5 | When Google refuses | Nothing shows on screen: no suggestions, and typing works as before. The loader and `PlaceSearch` already write one console line naming the API to enable (spec 030 Decision 5). A missing key or a script that does not load is caught the same way |
| 6 | The pin on the measure step | A picked place's location is kept as the flow's `pin` when no lawn is drawn yet, so the measure map opens on the house without a second Google lookup. Typing in Street address after a pick clears that pin (again only when nothing is drawn), and the measure step finds the typed address as before. Drawn shapes always win, as today |
| 7 | Server check | Unchanged: `referral_signup.validate_place` still refuses a postal code that is not 4 digits; the client check on Continue stays |
| 8 | Examples in the fields | Owner, 2026-12-05: Street address "14 Watervalspruit Street", Suburb "Sky City", City "Alberton", Postal code "1449". The postal code messages say "like 1449" on the client and the server |
| 9 | Phone layout | Inputs stay 16 px (no iOS zoom). The list opens under the field inside the step's scroll area, at most five rows of at least 44 px, and does not clip at 414 px. On a narrow screen the field scrolls to the top of the step's scroll area when it gets focus, so the list sits above the keyboard. A row is picked on `click`; `mousedown` is prevented so the field keeps focus on desktop and touch |
| 10 | Browser autofill | Street address keeps `autocomplete="address-line1"`: a saved address still fills all four fields in one tap, which is the same result |
| 11 | The portal's property address | The portal has no form where a customer adds or edits an address: My properties only shows them, and new properties come from an offer or from staff in Desk (spec 008, 019). Nothing to change there. Desk's Address map already has the spec 030 search |

## Doctypes

| Doctype | Standard or ours | What it does in this feature | New field or record, and why no standard one works |
| :--- | :--- | :--- | :--- |
| None | | Frontend only; the offer still sends street, suburb, city and postal code to the same API | None |

## Data

None. No new field, setting, record or patch.

## Phases

### Phase 1: autocomplete on the offer's address step

- Build: `getAddressParts` and `PlaceSearch.getAddress`; a `StreetAddressInput` component on the address step that loads Google on focus, lists suggestions and fills the four fields; the pin from the place (Decision 6); the new examples (Decision 8); the measure step skips the lookup when the flow already has a pin.
- Check automatically: Vitest for `getAddressParts` (suburb from each of the three types, city, 4 digit postal code, missing parts) and `getAddress`; Playwright `offer-address-autocomplete.spec.ts` with Google mocked: typing shows suggestions, a tap fills the four fields, the fields stay editable, and with the Google script blocked typing still works and no alert shows. `npm test`, `npm run typecheck`, the existing offer Playwright tests.
- Check by hand: on `evergro.local` open `/offer/<campaign>/address` at 1280 and 414 px, type "14 Waterval", pick a suggestion, see the four fields filled and the list not cut off; continue to the measure step and see the map on the house.

## Tests

- Unit: `frontend/src/services/measure/address.test.ts`, `places.test.ts`.
- Playwright: `frontend/e2e/offer-address-autocomplete.spec.ts`.

## Out of scope

- Autocomplete on other address fields (Desk, the waitlist, the details step: the details step only shows the address).
- Checking that the typed address exists before Continue.
- Any change to the server's address handling.

## Open questions

None. Decisions 3, 4, 6, 9, 10 and 11 were taken without the owner and are in `decisions-2026-12-02.md`.

## Progress

- 2026-12-05: Spec written.
