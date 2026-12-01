import { describe, expect, it } from "vitest";
import { formatArea, getBandText, hasEnoughCorners } from "./lawnText";

describe("lawn text", () => {
  it("rounds the area to whole square metres", () => {
    expect(formatArea(120.5)).toContain("121");
    expect(formatArea(120.4)).toContain("120");
    expect(formatArea(120.4)).toContain("m²");
  });

  it("says when nothing is measured", () => {
    expect(formatArea(null)).toBe("Not measured yet");
  });

  it("says a hand quote when no band covers the lawn", () => {
    expect(getBandText(null)).toBe("We will quote you by hand");
    expect(getBandText("100 to 150 m²")).toBe("100 to 150 m²");
  });

  it("needs three corners", () => {
    expect(hasEnoughCorners(2)).toBe(false);
    expect(hasEnoughCorners(3)).toBe(true);
  });
});
