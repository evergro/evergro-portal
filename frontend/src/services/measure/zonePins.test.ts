import { describe, expect, it } from "vitest";
import { countInside } from "./zonePins";

const SQUARE = [{ lat: -26.2, lng: 28.0 }, { lat: -26.2, lng: 28.01 }, { lat: -26.21, lng: 28.01 }, { lat: -26.21, lng: 28.0 }];

describe("counting waiting pins in the drawn shape", () => {
  it("counts only the pins inside", () => {
    const pins = [{ lat: -26.205, lng: 28.005 }, { lat: -26.5, lng: 28.5 }, { lat: -26.1891, lng: 27.999 }];
    expect(countInside(pins, SQUARE)).toBe(1);
  });

  it("counts none before a shape has three corners", () => {
    expect(countInside([{ lat: -26.205, lng: 28.005 }], undefined)).toBe(0);
    expect(countInside([{ lat: -26.205, lng: 28.005 }], SQUARE.slice(0, 2))).toBe(0);
  });
});
