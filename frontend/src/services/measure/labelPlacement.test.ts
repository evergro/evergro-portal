import { describe, expect, it } from "vitest";
import { getBox, placeLabel, type Point } from "./labelPlacement";

const SQUARE: Point[] = [{ x: 0, y: 0 }, { x: 300, y: 0 }, { x: 300, y: 200 }, { x: 0, y: 200 }];
const LABEL = { width: 120, height: 20 };

const covers = (spot: { left: number; top: number }, dot: Point) => dot.x >= spot.left && dot.x <= spot.left + LABEL.width && dot.y >= spot.top && dot.y <= spot.top + LABEL.height;

describe("placing a zone's name", () => {
  it("goes inside the zone along its top edge when nothing is there", () => {
    const spot = placeLabel(SQUARE, LABEL, []);
    expect(spot).toEqual({ left: 90, top: 6, isShown: true });
  });

  it("moves off a dot that sits where the name would go", () => {
    const dot = { x: 150, y: 14 };
    const spot = placeLabel(SQUARE, LABEL, [dot]);
    expect(spot.isShown).toBe(true);
    expect(covers(spot, dot)).toBe(false);
  });

  it("avoids every dot of a crowded row, and the old centre of the zone", () => {
    const dots = [{ x: 150, y: 14 }, { x: 20, y: 14 }, { x: 280, y: 14 }, { x: 150, y: 100 }];
    const spot = placeLabel(SQUARE, LABEL, dots);
    expect(spot.isShown).toBe(true);
    dots.forEach((dot) => expect(covers(spot, dot)).toBe(false));
  });

  it("goes just outside the zone when dots fill every spot inside", () => {
    const dots = Array.from({ length: 12 }, (_, row) => Array.from({ length: 16 }, (_, column) => ({ x: 10 + column * 19, y: 6 + row * 17 }))).flat();
    const spot = placeLabel(SQUARE, LABEL, dots);
    expect(spot.top + LABEL.height).toBeLessThanOrEqual(0);
    expect(spot.isShown).toBe(true);
  });

  it("stays inside a zone that is not a rectangle", () => {
    const triangle = [{ x: 0, y: 200 }, { x: 300, y: 200 }, { x: 150, y: 0 }];
    const spot = placeLabel(triangle, LABEL, []);
    expect(spot.top).toBeGreaterThan(50);
    expect(spot.left).toBeGreaterThan(0);
  });

  it("goes above a zone too small to hold it", () => {
    const small = [{ x: 0, y: 100 }, { x: 60, y: 100 }, { x: 60, y: 140 }, { x: 0, y: 140 }];
    const spot = placeLabel(small, LABEL, []);
    expect(spot.isShown).toBe(true);
    expect(spot.top + LABEL.height).toBeLessThanOrEqual(100);
  });

  it("is hidden until the pointer is over the zone when every spot has a dot", () => {
    const small = [{ x: 0, y: 100 }, { x: 60, y: 100 }, { x: 60, y: 140 }, { x: 0, y: 140 }];
    const dots = Array.from({ length: 40 }, (_, row) => Array.from({ length: 12 }, (_, column) => ({ x: -100 + column * 20, y: 20 + row * 8 }))).flat();
    expect(placeLabel(small, LABEL, dots).isShown).toBe(false);
  });

  it("keeps off a name already put down", () => {
    const taken = [{ left: 90, top: 6, right: 210, bottom: 26 }];
    const spot = placeLabel(SQUARE, LABEL, [], taken);
    expect(spot.top >= 26 || spot.left >= 210 || spot.left + LABEL.width <= 90).toBe(true);
  });

  it("measures the box of a path", () => {
    expect(getBox(SQUARE)).toEqual({ left: 0, top: 0, right: 300, bottom: 200 });
  });
});
