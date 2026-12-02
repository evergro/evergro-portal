# Property front image

Date: 2026-12-01
Status: **Done (Phase 1).** **Google billing and the production patch are in [spec 038](../038-production-go-live.md) Phase 3; lead addresses get no image ([spec 027](../027-waitlist-outside-our-zones.md) Decision 9).**

## Problem

Most properties have no photo, so the portal shows a leaf where the house should be, and staff cannot see a property at a glance.

## Goal

Every property with an address or a verified pin shows a picture of its front in the portal, taken from Google Street View, or the satellite view where Street View has no imagery. It refreshes only when the location changes, and a photo staff or the customer added is never replaced.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where it is stored (owner, 2026-12-01) | A private File attached to the Address, set as the standard `Address.image`, which the portal already shows (spec 008). No new field |
| 2 | Which location (owner) | The pin (`custom_latitude`, `custom_longitude`) when staff ticked **Verified by staff**; otherwise the address text (line 1, line 2, city, postal code, country), which Google geocodes itself, so there is no separate Geocoding call |
| 3 | No Street View imagery (owner) | The Street View **metadata** call is free and says whether imagery exists (`status` OK). Without it, a satellite Static Map (zoom 19) is used |
| 4 | Refresh only when the location changes | The file is named `property-front-<first 12 characters of the SHA-1 of the location>.jpg`. On every Address save the name is worked out again; a background job fetches a new image only when it differs. No field holds the old location |
| 5 | A photo someone added | `Address.image` is replaced only when it is empty or is an earlier front image (its file name starts with `property-front-`). An uploaded photo always wins |
| 6 | The key | `google_maps_api_key` from the site config, used only on the server; the image is stored, so the browser never sees the key or calls Google. If the key is limited to HTTP referrers, Google refuses server calls: the job logs one Error Log and the leaf stays. Assumed, confirm: the owner's key allows server calls to the Street View Static and Maps Static APIs |
| 7 | Size and camera | 640 × 400, `source=outdoor`, no heading, so Google points the camera from the nearest panorama at the location |
| 8 | Old files | The earlier front image File of that Address is deleted when a new one is saved, so files do not pile up |
| 9 | Existing addresses | A one-time patch queues the job for every Address that has a location and no photo. Safe to run twice: the job skips an address whose image already matches. Assumed, confirm for production (about 50 Google calls) |

## Data

No new doctype or field.

## Phases

### Phase 1: the image on save and in the portal

- `portal/services/front_image.py`: the location, the file name, the Google calls and the job. An `on_update` doc event on Address queues it after commit.
- Check: `bench --site test-portal.local run-tests --module portal.tests.test_front_image` (Google is mocked). By hand: save a demo Address on `evergro.local`, wait for the job, open the property in the portal.

## Tests

- The location: verified pin, address text, nothing.
- A changed location queues a job; the same location does not; an uploaded photo is never replaced.
- With Street View imagery the Street View image is stored; without it, the satellite image.
- A refused call leaves the image empty and logs an error.

## Out of scope

- Choosing the camera heading by hand, or more than one image.
- Showing the image in Desk lists.

## Open questions

- Decisions 6 and 9 are assumptions for the owner to confirm.

## Progress

- 2026-12-01: Spec written and Phase 1 built on `feat/023-property-front-image`. `test_front_image` 9 OK (Google mocked). Migrated `evergro.local` and `test-portal.local`; the patch queued the dev addresses without a photo.
- 2026-12-01: **Blocked on the owner:** the real key's Google Cloud project has no billing, so Google answers `REQUEST_DENIED` ("You must enable Billing"). On dev each queued job logged one Error Log (`Front image for Address ...`) and the leaf stays, as designed. Owner step: enable billing on the key's project and allow the Street View Static and Maps Static APIs for server calls (no referrer limit, or a second server key); then run `bench --site <site> execute portal.patches.queue_front_images.execute`. The portal wiring was checked on `evergro.local` with Google mocked: after the job, `Address.image` is `/private/files/property-front-<hash>.jpg` and the property's `photo` is the `get_private_image` URL, which `PropertyPhoto.vue` shows instead of the leaf (rolled back). No screenshot: no real image can be fetched yet.
