import { describe, expect, it } from "vitest";
import { MeasureEditor, type EditorState } from "./editor";
import { createFakeMaps, overlays, type FakeMap, type FakeMarker } from "./fakeMaps";

const CENTRE = { lat: -26.1, lng: 28.0 };
const GRASS = [
  { lat: -26.1, lng: 28.0 },
  { lat: -26.1, lng: 28.0002 },
  { lat: -26.1002, lng: 28.0002 },
  { lat: -26.1002, lng: 28.0 },
];
const INSIDE_GRASS = { lat: -26.1001, lng: 28.0001 };

function makeEditor(options: Partial<ConstructorParameters<typeof MeasureEditor>[2]> = {}) {
  const maps = createFakeMaps();
  let state: EditorState | null = null;
  const editor = new MeasureEditor(maps, document.createElement("div"), { centre: CENTRE, shapes: [], pin: CENTRE, isTapToAdd: true, onChange: (next) => (state = next), ...options });
  const map = (editor as any).map as FakeMap;
  return { editor, map, getState: () => state!, pin: () => (editor as any).pin as FakeMarker };
}

function drawGrass(map: FakeMap, editor: MeasureEditor) {
  GRASS.forEach((point) => map.tap(point));
  editor.finish();
}

describe("the type being drawn", () => {
  // The owner's bug: grass closed, Paving chosen, then a tap that lands on the grass turned the drawing back to grass
  it("stays Paving after a tap on a grass shape", () => {
    const { editor, map, getState } = makeEditor();
    drawGrass(map, editor);
    editor.setType("paving");
    map.tap(INSIDE_GRASS);
    map.tap({ lat: -26.1003, lng: 28.0003 });
    expect(getState().type).toBe("paving");
    expect(getState().drawing?.type).toBe("paving");
    expect(getState().totals.grass).toBeGreaterThan(0);
  });

  it("shows a selected shape's type, retypes only that shape, and goes back to the chosen type after", () => {
    const { editor, map, getState } = makeEditor();
    drawGrass(map, editor);
    editor.setType("paving");
    editor.select(0);
    expect(getState().type).toBe("grass");
    editor.select(null);
    expect(getState().type).toBe("paving");
  });

  it("retypes a selected shape when a type is picked", () => {
    const { editor, map, getState } = makeEditor();
    drawGrass(map, editor);
    editor.select(0);
    editor.setType("paving");
    expect(getState().shapes[0].type).toBe("paving");
  });
});

describe("Add point", () => {
  it("adds the map centre as the next corner", () => {
    const { editor, map, getState } = makeEditor({ isTapToAdd: false });
    map.setCenter({ lat: -26.1, lng: 28.0001 });
    editor.addCentrePoint();
    expect(getState().drawing?.points).toBe(1);
    expect((editor as any).drawing.points[0]).toEqual({ lat: -26.1, lng: 28.0001 });
  });

  it("closes the shape when the centre is back on the first corner", () => {
    const { editor, map, getState } = makeEditor({ isTapToAdd: false });
    GRASS.forEach((point) => {
      map.setCenter(point);
      editor.addCentrePoint();
    });
    map.setCenter({ lat: GRASS[0].lat + 0.000005, lng: GRASS[0].lng });
    editor.addCentrePoint();
    expect(getState().drawing).toBeNull();
    expect(getState().shapes).toHaveLength(1);
  });

  it("ignores taps on the map when tap-to-add is off (phones move the map instead)", () => {
    const { map, getState } = makeEditor({ isTapToAdd: false });
    map.tap(INSIDE_GRASS);
    expect(getState().drawing).toBeNull();
  });
});

describe("the pin", () => {
  it("never drags; with touch it sits at the map centre and follows it only between Move pin and Done", () => {
    const moved: unknown[] = [];
    const { editor, map, pin, getState } = makeEditor({ isTapToAdd: false, onPinMoved: (point) => moved.push(point) });
    expect(pin().getDraggable()).toBe(false);
    expect(getState().isCrosshairShown).toBe(true);
    map.setCenter({ lat: -26.3, lng: 28.3 });
    expect(pin().getPosition().toJSON()).toEqual(CENTRE);
    editor.setPinMovable(true);
    expect(getState().isPinMovable).toBe(true);
    expect(getState().isCrosshairShown).toBe(false);
    expect(pin().getPosition().toJSON()).toEqual({ lat: -26.3, lng: 28.3 });
    map.setCenter({ lat: -26.11, lng: 28.01 });
    expect(pin().getPosition().toJSON()).toEqual({ lat: -26.11, lng: 28.01 });
    editor.setPinMovable(false);
    expect(moved).toEqual([{ lat: -26.11, lng: 28.01 }]);
    expect(getState().isCrosshairShown).toBe(true);
    map.setCenter({ lat: -26.5, lng: 28.5 });
    expect(pin().getPosition().toJSON()).toEqual({ lat: -26.11, lng: 28.01 });
  });

  it("with a mouse, Move pin waits for a click, which places the pin and ends the move; no crosshair at all", () => {
    const moved: unknown[] = [];
    const { editor, map, pin, getState } = makeEditor({ onPinMoved: (point) => moved.push(point) });
    expect(getState().isCrosshairShown).toBe(false);
    editor.setPinMovable(true);
    map.setCenter({ lat: -26.3, lng: 28.3 });
    expect(pin().getPosition().toJSON()).toEqual(CENTRE);
    map.tap({ lat: -26.12, lng: 28.02 });
    expect(pin().getPosition().toJSON()).toEqual({ lat: -26.12, lng: 28.02 });
    expect(moved).toEqual([{ lat: -26.12, lng: 28.02 }]);
    expect(getState().isPinMovable).toBe(false);
    expect(getState().drawing).toBeNull();
    map.tap(INSIDE_GRASS);
    expect(getState().drawing?.points).toBe(1);
  });

  it("stays where it is when the search finds an address, once it has been placed", () => {
    const { editor, pin } = makeEditor();
    editor.goTo({ lat: -26.2, lng: 28.1 }, null);
    expect(pin().getPosition().toJSON()).toEqual(CENTRE);
  });

  it("is placed by the search when the property has none yet", () => {
    const { editor, pin } = makeEditor({ pin: null });
    editor.goTo({ lat: -26.2, lng: 28.1 }, null);
    expect(pin().getPosition().toJSON()).toEqual({ lat: -26.2, lng: 28.1 });
  });
});

describe("the map", () => {
  it("hides every default Google control", () => {
    const { map } = makeEditor();
    expect(map.options.disableDefaultUI).toBe(true);
  });
});

describe("the dotted preview", () => {
  const guide = (editor: MeasureEditor, name: "guide" | "closingHint") => ((editor as any).drawing[name].options.path ?? []) as unknown[];

  it("runs from the last point to the cursor with a mouse, and back to the first point from three points", () => {
    const { editor, map } = makeEditor();
    map.tap(GRASS[0]);
    map.trigger("mousemove", { latLng: { toJSON: () => INSIDE_GRASS } });
    expect(guide(editor, "guide")).toEqual([GRASS[0], INSIDE_GRASS]);
    expect(guide(editor, "closingHint")).toEqual([]);
    map.tap(GRASS[1]);
    map.tap(GRASS[2]);
    map.trigger("mousemove", { latLng: { toJSON: () => INSIDE_GRASS } });
    expect(guide(editor, "guide")).toEqual([GRASS[2], INSIDE_GRASS]);
    expect(guide(editor, "closingHint")).toEqual([INSIDE_GRASS, GRASS[0]]);
    expect((editor as any).drawing.guide.options.icons).toHaveLength(1);
  });

  it("runs to the crosshair on touch", () => {
    const { editor, map } = makeEditor({ isTapToAdd: false });
    map.setCenter(GRASS[0]);
    editor.addCentrePoint();
    map.setCenter(GRASS[1]);
    expect(guide(editor, "guide")).toEqual([GRASS[0], GRASS[1]]);
    map.setCenter(GRASS[2]);
    editor.addCentrePoint();
    map.setCenter(GRASS[3]);
    editor.addCentrePoint();
    expect(guide(editor, "closingHint")).toEqual([GRASS[3], GRASS[0]]);
  });

  it("is hidden while the pin is being placed", () => {
    const { editor, map } = makeEditor({ isTapToAdd: false });
    map.setCenter(GRASS[0]);
    editor.addCentrePoint();
    editor.setPinMovable(true);
    map.setCenter(GRASS[1]);
    expect(guide(editor, "guide")).toEqual([]);
  });
});

describe("a read-only map (a verified drawing in Desk)", () => {
  const readOnly = (options: Partial<ConstructorParameters<typeof MeasureEditor>[2]> = {}) => makeEditor({ shapes: [{ type: "grass", path: GRASS }], isReadOnly: true, ...options });

  it("shows the drawing and its totals", () => {
    const { editor } = readOnly();
    expect(editor.getState().shapes).toHaveLength(1);
    expect(editor.getState().totals.grass).toBeGreaterThan(0);
  });

  it("ignores clicks, Add point, keys, type changes and pin moves", () => {
    const moved: unknown[] = [];
    const { editor, map, pin } = readOnly({ onPinMoved: (point) => moved.push(point) });
    const before = JSON.stringify(editor.getShapes());
    map.tap({ lat: -26.1003, lng: 28.0003 });
    editor.addCentrePoint();
    editor.select(0);
    editor.setType("paving");
    editor.setPinMovable(true);
    map.setCenter({ lat: -26.3, lng: 28.3 });
    for (const key of ["Delete", "Backspace", "Enter", "Escape"]) expect(editor.handleKey(new KeyboardEvent("keydown", { key }))).toBe(false);
    expect(editor.getState()).toMatchObject({ drawing: null, selected: null, isPinMovable: false });
    expect(JSON.stringify(editor.getShapes())).toBe(before);
    expect(pin().getPosition().toJSON()).toEqual(CENTRE);
    expect(moved).toEqual([]);
  });

  it("moves the view to a searched place without placing or moving the pin", () => {
    const moved: unknown[] = [];
    const withPin = readOnly({ onPinMoved: (point) => moved.push(point) });
    withPin.editor.goTo({ lat: -26.2, lng: 28.1 }, null);
    expect(withPin.editor.getCentre()).toEqual({ lat: -26.2, lng: 28.1 });
    expect(withPin.pin().getPosition().toJSON()).toEqual(CENTRE);
    const withoutPin = readOnly({ pin: null, onPinMoved: (point) => moved.push(point) });
    withoutPin.editor.goTo({ lat: -26.2, lng: 28.1 }, null);
    expect(withoutPin.editor.getState().hasPin).toBe(false);
    expect(moved).toEqual([]);
  });
});

describe("showPlace (the zone map's search)", () => {
  it("goes no closer than the zoom it is given and never touches the pin", () => {
    const { editor, map, pin } = makeEditor();
    editor.showPlace({ lat: -26.5, lng: 28.36 }, null, 15);
    expect(editor.getCentre()).toEqual({ lat: -26.5, lng: 28.36 });
    expect(map.getZoom()).toBe(15);
    expect(pin().getPosition().toJSON()).toEqual(CENTRE);
  });
});

describe("outlines (other zones on the zone map)", () => {
  const OTHER_ZONE = [
    { lat: -26.2, lng: 28.0 },
    { lat: -26.2, lng: 28.01 },
    { lat: -26.21, lng: 28.01 },
    { lat: -26.21, lng: 28.0 },
  ];

  it("draws faint and unclickable, outside the shapes, so a click inside one still adds a corner", () => {
    const { editor, map, getState } = makeEditor({ pin: null, outlines: [{ path: OTHER_ZONE, label: "Demo zone · Tuesday" }] });
    const outline = map.polygons[0];
    expect(outline.options).toMatchObject({ clickable: false, strokeWeight: 1 });
    expect(outline.options.fillOpacity).toBeLessThan(0.45);
    expect(editor.getShapes()).toEqual([]);
    map.tap({ lat: -26.205, lng: 28.005 });
    expect(getState().drawing?.points).toBe(1);
  });
});

describe("dots (properties and waitlisted leads on the zone map)", () => {
  it("draws one unclickable marker per dot in its colour, and a click on the map still adds a corner", () => {
    const dots = [
      { position: { lat: -26.205, lng: 28.005 }, kind: "property" as const },
      { position: { lat: -26.206, lng: 28.006 }, kind: "waiting" as const },
    ];
    const { editor, map, getState } = makeEditor({ pin: null, dots });
    const markers = (editor as any).dots as FakeMarker[];
    expect(markers.map((marker) => [marker.options.clickable, marker.options.icon.fillColor])).toEqual([
      [false, "#073b24"],
      [false, "#e5d403"],
    ]);
    map.tap({ lat: -26.205, lng: 28.005 });
    expect(getState().drawing?.points).toBe(1);
  });
});

describe("sizes and the cursor (spec 045)", () => {
  it("draws no size label on a shape or a shape being drawn, and still selects a shape from the list", () => {
    const before = overlays.length;
    const { editor, map, getState } = makeEditor({ shapes: [{ type: "grass", path: GRASS }] });
    GRASS.slice(0, 3).forEach((point) => map.tap({ lat: point.lat - 0.001, lng: point.lng }));
    expect(overlays.length).toBe(before);
    expect(getState().shapes[0].area).toBeGreaterThan(0);
    editor.cancel();
    editor.select(0);
    expect(getState().selected).toBe(0);
  });

  it("shows a crosshair cursor on a map a mouse draws on, and the hand elsewhere", () => {
    expect(makeEditor().map.options.draggableCursor).toBe("crosshair");
    expect(makeEditor({ isReadOnly: true }).map.options.draggableCursor).toBeNull();
    expect(makeEditor({ isTapToAdd: false }).map.options.draggableCursor).toBeNull();
  });

  it("still names a zone on the zone map", () => {
    const before = overlays.length;
    makeEditor({ pin: null, outlines: [{ path: GRASS, label: "Zone A · Tuesday" }] });
    expect(overlays.length).toBe(before + 1);
  });
});
