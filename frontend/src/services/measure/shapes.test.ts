import { describe, expect, it } from "vitest";
import { formatSquareMetres, getPathArea, getTotals, isClosable, parseShapes } from "./shapes";

// About 10 m by 10 m near Johannesburg: 0.0000898° of latitude is 10 m, and longitude shrinks by cos(26.1°)
const square = (lat: number, lng: number) => [
  { lat, lng },
  { lat: lat + 0.0000898, lng },
  { lat: lat + 0.0000898, lng: lng + 0.0001001 },
  { lat, lng: lng + 0.0001001 },
];

describe("shape areas", () => {
  it("measures a 10 m square as about 100 m², the same as Google's computeArea", () => {
    expect(getPathArea(square(-26.1, 28.0))).toBeCloseTo(100, -0.5);
  });

  it("gives a 0.0001° square at the equator 123.92 m², the exact figure the server test also checks", () => {
    expect(getPathArea([{ lat: 0, lng: 0 }, { lat: 0.0001, lng: 0 }, { lat: 0.0001, lng: 0.0001 }, { lat: 0, lng: 0.0001 }])).toBeCloseTo(123.92, 2);
  });

  it("is the same whichever way round the shape was drawn", () => {
    expect(getPathArea(square(-26.1, 28.0).reverse())).toBeCloseTo(getPathArea(square(-26.1, 28.0)), 6);
  });

  it("gives no area to fewer than three points", () => {
    expect(getPathArea(square(-26.1, 28.0).slice(0, 2))).toBe(0);
    expect(isClosable(square(-26.1, 28.0).slice(0, 2))).toBe(false);
  });

  it("adds up grass and paving separately, several shapes each", () => {
    const totals = getTotals([
      { type: "grass", path: square(-26.1, 28.0) },
      { type: "grass", path: square(-26.2, 28.0) },
      { type: "paving", path: square(-26.3, 28.0) },
    ]);
    expect(totals.grass).toBeCloseTo(200, -1);
    expect(totals.paving).toBeCloseTo(100, -0.5);
  });

  it("shows whole square metres", () => {
    expect(formatSquareMetres(1234.4)).toMatch(/^1\s?234 m²$/);
  });
});

describe("parseShapes", () => {
  it("reads JSON from a form field and drops unreadable shapes", () => {
    const value = JSON.stringify([{ type: "grass", path: square(-26.1, 28.0) }, { type: "roof", path: square(-26.1, 28.0) }, { type: "paving", path: [] }]);
    expect(parseShapes(value)).toEqual([{ type: "grass", path: square(-26.1, 28.0) }]);
  });

  it("gives an empty list for nothing or bad JSON", () => {
    expect(parseShapes(null)).toEqual([]);
    expect(parseShapes("{")).toEqual([]);
  });
});
