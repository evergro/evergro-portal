import { describe, expect, it } from "vitest";
import type { OfferPackage } from "@/types";
import { getHiddenPackages, getMeasuredText, getMonthlyTotal, getPhoneOrder, isDealLost, PHONE_HEADING_ORDER } from "./plan";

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

describe("isDealLost", () => {
  const deal = { type: "Free first cut", label: "Your first cut is free", value: null, item: null, couponCode: null, package: null, isLostWithCleanUp: true };
  const addOns = [
    { id: "SRV-CLEANUP", name: "Clean-up", description: "", perMonth: null, onceOff: 650, ratePerSquareMetre: null, isSuggested: false },
    { id: "SRV-POOL-SKIM-ADDON", name: "Pool", description: "", perMonth: 250, onceOff: null, ratePerSquareMetre: null, isSuggested: false },
  ];
  it("loses a referral's free first cut when a once-off clean-up is chosen", () => {
    expect(isDealLost(deal, addOns, ["SRV-CLEANUP"])).toBe(true);
  });
  it("keeps it with a monthly add-on or none", () => {
    expect(isDealLost(deal, addOns, ["SRV-POOL-SKIM-ADDON"])).toBe(false);
    expect(isDealLost(deal, addOns, [])).toBe(false);
  });
  it("keeps any other deal", () => {
    expect(isDealLost({ ...deal, isLostWithCleanUp: false }, addOns, ["SRV-CLEANUP"])).toBe(false);
  });
});

describe("getMonthlyTotal", () => {
  const addOns = [
    { id: "SVC-POOP-SCOOP", name: "Poop scoop", description: "", perMonth: 250, onceOff: null, ratePerSquareMetre: null, isSuggested: true },
    { id: "SRV-CLEANUP", name: "Clean-up", description: "", perMonth: null, onceOff: 650, ratePerSquareMetre: null, isSuggested: false },
  ];
  it("adds the chosen monthly add-ons to the package, as the sign-up does, and leaves out a once-off", () => {
    expect(getMonthlyTotal(1678.4, addOns, ["SVC-POOP-SCOOP", "SRV-CLEANUP"])).toBe(1928.4);
  });
  it("is the package price with no add-on, and null for a package without a price", () => {
    expect(getMonthlyTotal(1678.4, addOns, [])).toBe(1678.4);
    expect(getMonthlyTotal(null, addOns, ["SVC-POOP-SCOOP"])).toBeNull();
  });
});

describe("getHiddenPackages", () => {
  const make = (id: string, perMonth: number | null, measures: [string, number][]) =>
    ({ id, name: id, perMonth, measures: measures.map(([measure, area]) => ({ measure, label: measure, area, perVisit: 0 })) }) as unknown as OfferPackage;
  const essential = make("Essential", 1678.4, [["Lawn", 699]]);
  const standardNoBeds = make("Standard", 1678.4, [["Lawn", 699], ["Garden beds", 0]]);

  it("leaves out a package that costs the same only because its area was not drawn", () => {
    expect(getHiddenPackages([essential, standardNoBeds], "Essential")).toEqual([{ id: "Standard", name: "Standard", missing: ["garden beds"] }]);
  });

  it("keeps it when beds are drawn, when it is recommended, or when the price differs", () => {
    expect(getHiddenPackages([essential, make("Standard", 1678.4, [["Lawn", 699], ["Garden beds", 20]])], "Essential")).toEqual([]);
    expect(getHiddenPackages([essential, standardNoBeds], "Standard")).toEqual([]);
    expect(getHiddenPackages([essential, make("Standard", 1800, [["Lawn", 699], ["Garden beds", 0]])], "Essential")).toEqual([]);
  });
});
