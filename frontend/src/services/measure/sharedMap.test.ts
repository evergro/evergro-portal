import { describe, expect, it } from "vitest";
import { MeasureEditor } from "./editor";
import { createFakeMaps, madeMaps, type FakeMap } from "./fakeMaps";
import { ZoneOverview } from "./overview";
import { loadWhenVisible } from "./sharedMap";

const CENTRE = { lat: -26.1, lng: 28.0 };
const SHAPE = [CENTRE, { lat: -26.1, lng: 28.001 }, { lat: -26.101, lng: 28.001 }];
const listenerCount = (map: FakeMap) => Object.values(map.listeners).flat().length;

describe("one map a page (spec 051)", () => {
  it("moves the same map to the next screen and clears the last one off it", () => {
    const maps = createFakeMaps();
    const before = madeMaps.length;
    const [first, second] = [document.createElement("div"), document.createElement("div")];
    const editor = new MeasureEditor(maps, first, { centre: CENTRE, shapes: [{ type: "grass", path: SHAPE }], pin: CENTRE });
    const map = madeMaps[before];
    const node = first.firstElementChild;
    const listeners = listenerCount(map);
    const next = new MeasureEditor(maps, second, { centre: CENTRE, shapes: [] });
    expect(madeMaps.length).toBe(before + 1);
    expect(second.firstElementChild).toBe(node);
    expect(first.childElementCount).toBe(0);
    expect(listenerCount(map)).toBe(listeners);
    expect(map.polygons.filter((polygon) => polygon.map)).toHaveLength(0);
    // The first screen tearing down late must not touch the second's listeners
    editor.destroy();
    expect(listenerCount(map)).toBe(listeners);
    next.destroy();
    expect(listenerCount(map)).toBe(0);
  });

  it("tells the zone overview its map was taken, and resets the settings it changed", () => {
    const maps = createFakeMaps();
    const before = madeMaps.length;
    const overview = new ZoneOverview(maps, document.createElement("div"));
    new MeasureEditor(maps, document.createElement("div"), { centre: CENTRE, shapes: [] });
    expect(overview.isReleased).toBe(true);
    expect(madeMaps.length).toBe(before + 1);
    expect(madeMaps[before].options).toMatchObject({ mapTypeId: "satellite", zoomControl: false, draggableCursor: "crosshair" });
  });
});

describe("loadWhenVisible", () => {
  it("gives nothing when the box was replaced while loading", async () => {
    const box = document.body.appendChild(document.createElement("div"));
    expect(await loadWhenVisible(box, async () => "maps")).toBe("maps");
    expect(await loadWhenVisible(box, async () => (box.remove(), "maps"))).toBeNull();
  });
});
