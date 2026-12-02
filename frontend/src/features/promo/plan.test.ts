import { describe, expect, it } from "vitest";
import type { OfferPackage } from "@/types";
import { getMeasuredText, getPhoneOrder, PHONE_HEADING_ORDER } from "./plan";

const make = (id: string, measures: OfferPackage["measures"] = []) => ({ id, measures }) as OfferPackage;
const packages = [make("PKG-ESSENTIAL"), make("PKG-STANDARD"), make("PKG-PREMIUM")];

describe("getPhoneOrder", () => {
  it("puts the recommended package first and the others after the Other packages heading, in price order", () => {
    const order = getPhoneOrder(packages, "PKG-STANDARD");
    expect(order["PKG-STANDARD"]).toBe(0);
    expect(order["PKG-ESSENTIAL"]).toBeGreaterThan(PHONE_HEADING_ORDER);
    expect(order["PKG-PREMIUM"]).toBeGreaterThan(order["PKG-ESSENTIAL"]);
  });
  it("keeps price order when nothing is recommended", () => {
    const order = getPhoneOrder(packages, null);
    expect(Object.keys(order).sort((a, b) => order[a] - order[b])).toEqual(["PKG-ESSENTIAL", "PKG-STANDARD", "PKG-PREMIUM"]);
  });
});

describe("getMeasuredText", () => {
  it("lists only the drawn areas the package prices", () => {
    const item = make("PKG-STANDARD", [
      { measure: "Lawn", label: "Mowing and edging", area: 700.4, perVisit: 420 },
      { measure: "Paving", label: "Hard surface blowing", area: 150, perVisit: 15 },
      { measure: "Garden beds", label: "Garden bed turning and weeding", area: 0, perVisit: 0 },
    ]);
    expect(getMeasuredText(item)).toBe("Lawn 700 m², paving 150 m²");
  });
});
