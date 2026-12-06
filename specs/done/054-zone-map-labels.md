# Zone names that never hide a property

Date: 2026-12-06
Status: **Done.**

## Problem

On the zone maps each zone's name sits at the middle of the zone. It covers the properties and waiting dots there, so staff cannot see or tap them.

## Goal

Every zone name stays readable and never covers a dot. The name moves to the nearest free spot, sits under the dots, and a zone too small for its name at the current zoom shows it only when the pointer is over the zone.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | Where the name goes | The first free spot inside the zone from its top edge down (middle, left, right per row), then just above or below the zone. A spot is free when no dot or property pin is within 12 px of the name. Worked out again at every zoom |
| 2 | Layer | The pane under Google's markers, so a dot is always drawn over a name. The name never takes a tap (already so) |
| 3 | Look | Smaller (11 px), 82% white, and the weekday as a short dark badge ("Tue", the full day in the tooltip) |
| 4 | Too small or crowded | A zone too small to hold its name gets it just above or below the zone (screenshots at 414 px showed hover-only names are never seen on a phone). Hidden until the pointer is over the zone only when every spot has a dot or another name. Two names never sit on each other |
| 5 | Where it applies | The zone map view (051), and the other zones outlined on the zone form map. The measuring screens draw no zone names |
| 6 | Choice between looks | Decided by screenshots with demo dots under the old centre position (assumed, owner away) |

## Doctypes

None. No data change.

## Data

None.

## Phases

### Phase 1: free spot, under the dots

- Build: `labelPlacement.ts` (pure pixel geometry), the label class in `overlays.ts` using it, `overview.ts` and `editor.ts` passing the dots and the weekday badge.
- Check automatically: Vitest for the placement (a name avoids dot positions); Playwright that a dot under the old centre position is clickable and shows its card.
- Check by hand: the zone map with several dots in one zone, at overview zoom and zoomed in, at 1280 and 414 px.

### Phase 2: guide screenshots

- Build: the screenshots of `see-the-zone-map.md` retaken, the guide text updated.
- Check by hand: look at them.

## Tests

- Unit: placement (free spot, crowded row, outside fallback, triangle, too small).
- Playwright: the dot under the old label position is clickable.

## Out of scope

Moving a name while a pin is dragged; clustering dots.

## Open questions

None.

## Progress

- 2026-12-06: Spec written.
- 2026-12-06: Built both phases. Looks tried by screenshot with dots under the old centre (1280 and 414 px, overview and zoomed): names at the top edge inside the zone, 82% white, weekday badge, pane under the markers. Changed from the plan: hover-only for small zones was dropped for names above or below the zone (no hover on a phone), and names avoid each other. Placement is in `labelPlacement.ts` with Vitest; Playwright `zone-map-view` has a dot under the old centre that opens its card. Existing map e2e filters now match the name without the weekday. Guide screenshots retaken with a new `zone-map-names` pair. Not checked: WebKit and a real iPhone.
