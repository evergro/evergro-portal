import { describe, expect, it } from "vitest";
import type { OfferAddOn, OfferPackage } from "@/types";
import { findPackageBySlug, FREQUENCY_CHOICES, getFrequencyHint, getNextPillId, getPlanGroups, getPlanSlug, getStartingPackageId, getAddOnPriceText, getPlanFeatures, getStartingAddOns, isAddOnChoosable, getHiddenPackages, getMeasuredText, getAddOnTotals, getMonthlyTotal, isDealLost } from "./plan";

const make = (id: string, measures: OfferPackage["measures"] = [], includes: string[] = []) => ({ id, label: id.replace("PKG-", "").charAt(0) + id.replace("PKG-", "").slice(1).toLowerCase(), measures, includes }) as OfferPackage;
const packages = [make("PKG-ESSENTIAL"), make("PKG-STANDARD"), make("PKG-PREMIUM")];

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
    { id: "SRV-CLEANUP", name: "Clean-up", description: "", perMonth: null, onceOff: 650, ratePerSquareMetre: null, area: null, missingMeasure: null, isSuggested: false },
    { id: "SRV-POOL-SKIM-ADDON", name: "Pool", description: "", perMonth: 250, onceOff: null, ratePerSquareMetre: null, area: null, missingMeasure: null, isSuggested: false },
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
    { id: "SVC-POOP-SCOOP", name: "Poop scoop", description: "", perMonth: 250, onceOff: null, ratePerSquareMetre: null, area: null, missingMeasure: null, isSuggested: true },
    { id: "SRV-CLEANUP", name: "Clean-up", description: "", perMonth: null, onceOff: 650, ratePerSquareMetre: null, area: null, missingMeasure: null, isSuggested: false },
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
    ({ id, name: id, label: id, perMonth, measures: measures.map(([measure, area]) => ({ measure, label: measure, area, perVisit: 0 })) }) as unknown as OfferPackage;
  const essential = make("Essential", 1678.4, [["Lawn", 699]]);
  const standardNoBeds = make("Standard", 1678.4, [["Lawn", 699], ["Garden beds", 0]]);

  it("leaves out a package that costs the same only because its area was not drawn", () => {
    expect(getHiddenPackages([essential, standardNoBeds], "Essential")).toEqual([{ id: "Standard", label: "Standard", missing: ["garden beds"] }]);
  });

  it("keeps it when beds are drawn, when it is recommended, or when the price differs", () => {
    expect(getHiddenPackages([essential, make("Standard", 1678.4, [["Lawn", 699], ["Garden beds", 20]])], "Essential")).toEqual([]);
    expect(getHiddenPackages([essential, standardNoBeds], "Standard")).toEqual([]);
    expect(getHiddenPackages([essential, make("Standard", 1800, [["Lawn", 699], ["Garden beds", 0]])], "Essential")).toEqual([]);
  });
});

const addOn = (fields: Partial<OfferAddOn>) => ({ id: "X", name: "X", description: "", perMonth: null, onceOff: null, ratePerSquareMetre: null, area: null, missingMeasure: null, isSuggested: false, ...fields }) as OfferAddOn;

describe("getAddOnPriceText", () => {
  it("prices weed control for the paving drawn, a month", () => {
    expect(getAddOnPriceText(addOn({ perMonth: 87, area: { measure: "paving", squareMetres: 150, rate: 0.58 } }))).toBe("R87 a month · 150 m² of paving");
  });
  it("asks for the paving when none is drawn, and the add-on cannot be chosen", () => {
    const weed = addOn({ missingMeasure: "paving" });
    expect(getAddOnPriceText(weed)).toBe("Draw your paving to see this price");
    expect(isAddOnChoosable(weed)).toBe(false);
  });
  it("shows the clean-up once-off and a monthly add-on a month", () => {
    expect(getAddOnPriceText(addOn({ onceOff: 1842 }))).toMatch(/^R1\s842 once-off$/);
    expect(getAddOnPriceText(addOn({ perMonth: 250 }))).toBe("R250 a month");
    expect(isAddOnChoosable(addOn({ onceOff: 1842 }))).toBe(true);
  });
});

describe("getPlanFeatures", () => {
  const plan = (id: string, name: string, includes: string[]) => ({ id, name, label: name, includes }) as OfferPackage;
  const list = [plan("E", "Essential", ["Mowing", "Blowing", "Green waste"]), plan("S", "Standard", ["Mowing", "Blowing", "Beds", "Green waste"]), plan("P", "Premium", ["Mowing", "Blowing", "Beds", "Green waste", "GreenCare", "Birthday"])];
  it("lists everything for the first package", () => {
    expect(getPlanFeatures(list, list[0])).toEqual({ basedOn: null, items: ["Mowing", "Blowing", "Green waste"] });
  });
  it("lists only what each next package adds to the one before", () => {
    expect(getPlanFeatures(list, list[1])).toEqual({ basedOn: "Essential", items: ["Beds"] });
    expect(getPlanFeatures(list, list[2])).toEqual({ basedOn: "Standard", items: ["GreenCare", "Birthday"] });
  });
});

describe("the clean-up after Longer than that (spec 048)", () => {
  const required = addOn({ id: "SRV-CLEANUP", onceOff: 650, isSuggested: true, isRequired: true });
  const pool = addOn({ id: "POOL", perMonth: 250 });

  it("cannot be unticked", () => {
    expect(isAddOnChoosable(required)).toBe(false);
    expect(isAddOnChoosable(pool)).toBe(true);
  });

  it("is always ticked, also over the visitor's earlier choice", () => {
    expect(getStartingAddOns([required, pool], ["POOL"])).toEqual(["POOL", "SRV-CLEANUP"]);
    expect(getStartingAddOns([required, pool], [])).toEqual(["SRV-CLEANUP"]);
  });

  it("drops an earlier choice that is no longer offered", () => {
    expect(getStartingAddOns([pool], ["SRV-CLEANUP"])).toEqual([]);
  });
});

describe("the summary's add-ons (spec 052)", () => {
  const addOn = (id: string, perMonth: number | null, onceOff: number | null) => ({ id, perMonth, onceOff }) as never;
  it("lists the chosen ones and adds up only the once-off", () => {
    const totals = getAddOnTotals([addOn("scoop", 150, null), addOn("cleanup", null, 650.5), addOn("weeds", 90, null)], ["cleanup", "scoop"]);
    expect(totals.chosen.map((item) => item.id)).toEqual(["scoop", "cleanup"]);
    expect(totals.onceOff).toBe(650.5);
  });
});

describe("the pills (spec 060)", () => {
  const ids = packages.map((item) => item.id);

  it("names a package in the address by its lowercase word and finds it again", () => {
    expect(getPlanSlug("PKG-STANDARD")).toBe("standard");
    expect(findPackageBySlug(packages, "premium")?.id).toBe("PKG-PREMIUM");
    expect(findPackageBySlug(packages, "STANDARD")?.id).toBe("PKG-STANDARD");
    expect(findPackageBySlug(packages, "gold")).toBeUndefined();
    expect(findPackageBySlug(packages, ["standard"])).toBeUndefined();
  });

  it("opens on the address's package, else the earlier choice, else the recommended one, else the cheapest", () => {
    expect(getStartingPackageId(packages, "PKG-STANDARD", "premium", "PKG-ESSENTIAL")).toBe("PKG-PREMIUM");
    expect(getStartingPackageId(packages, "PKG-STANDARD", undefined, "PKG-ESSENTIAL")).toBe("PKG-ESSENTIAL");
    expect(getStartingPackageId(packages, "PKG-STANDARD", undefined, "")).toBe("PKG-STANDARD");
    expect(getStartingPackageId(packages, "PKG-STANDARD", "nonsense", "PKG-GONE")).toBe("PKG-STANDARD");
    expect(getStartingPackageId(packages, null, undefined, "")).toBe("PKG-ESSENTIAL");
    expect(getStartingPackageId([], null, undefined, "")).toBe("");
  });

  it("moves with the arrow keys, wraps, and ignores other keys", () => {
    expect(getNextPillId(ids, "PKG-ESSENTIAL", "ArrowRight")).toBe("PKG-STANDARD");
    expect(getNextPillId(ids, "PKG-PREMIUM", "ArrowRight")).toBe("PKG-ESSENTIAL");
    expect(getNextPillId(ids, "PKG-ESSENTIAL", "ArrowLeft")).toBe("PKG-PREMIUM");
    expect(getNextPillId(ids, "PKG-STANDARD", "Home")).toBe("PKG-ESSENTIAL");
    expect(getNextPillId(ids, "PKG-STANDARD", "End")).toBe("PKG-PREMIUM");
    expect(getNextPillId(ids, "PKG-STANDARD", "Tab")).toBeNull();
    expect(getNextPillId(ids, "PKG-GONE", "ArrowRight")).toBeNull();
  });

  it("splits a package into what it adds and what it keeps from the one below", () => {
    const list = [make("PKG-ESSENTIAL", [], ["Mowing"]), make("PKG-STANDARD", [], ["Mowing", "Beds"]), make("PKG-PREMIUM", [], ["Mowing", "Beds", "Fertilization"])];
    expect(getPlanGroups(list, list[0])).toEqual({ basedOn: null, added: [], kept: ["Mowing"] });
    expect(getPlanGroups(list, list[1])).toEqual({ basedOn: "Essential", added: ["Beds"], kept: ["Mowing"] });
    expect(getPlanGroups(list, list[2])).toEqual({ basedOn: "Standard", added: ["Fertilization"], kept: ["Mowing", "Beds"] });
  });
});

describe("the frequency switch (spec 060)", () => {
  it("says Biweekly for what the server calls Fortnightly, with every 2 weeks beside it", () => {
    expect(FREQUENCY_CHOICES.map((choice) => [choice.value, choice.label])).toEqual([["Weekly", "Weekly"], ["Fortnightly", "Biweekly"]]);
    expect(getFrequencyHint("Fortnightly")).toBe("every 2 weeks");
    expect(getFrequencyHint("Weekly")).toBe("every week");
    expect(getFrequencyHint("")).toBe("every week");
  });
});
