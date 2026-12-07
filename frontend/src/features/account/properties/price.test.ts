import { describe, expect, it } from "vitest";
import type { OfferAddOn, OfferPackage, PropertyOffer } from "@/types";
import { formatStartDate, getMonthlyTotal, getOnceOffTotal, getPriceCards } from "./price";

const make = (id: string, perMonth: number | null): OfferPackage => ({
  id,
  name: id,
  label: id,
  tagline: "",
  summary: "",
  frequency: "Weekly",
  visitsPerMonth: 4,
  includes: [],
  lines: [],
  measures: [],
  perVisit: perMonth == null ? null : perMonth / 4,
  perMonth,
  monthlyExtra: 0,
  monthlyExtraItem: null,
  isQuote: perMonth == null,
});
const poop: OfferAddOn = { id: "POOP", name: "Poop scoop", description: "", perMonth: 250, onceOff: null, ratePerSquareMetre: null, area: null, missingMeasure: null, isSuggested: false };
const offer: PropertyOffer = {
  isVerified: true,
  packages: [make("ESSENTIAL", 1740), make("STANDARD", 1916), make("PREMIUM", 2456)],
  fortnightlyPackages: [make("ESSENTIAL", 870)],
  recommendationId: "STANDARD",
  addOns: [poop],
  startDates: ["2026-12-08"],
  hasCard: true,
};

describe("Your price", () => {
  it("puts the recommended package first and keeps the others in price order", () => {
    expect(getPriceCards(offer, "Weekly").map((item) => item.id)).toEqual(["STANDARD", "ESSENTIAL", "PREMIUM"]);
  });

  it("shows the fortnightly prices for every two weeks", () => {
    expect(getPriceCards(offer, "Fortnightly").map((item) => item.perMonth)).toEqual([870]);
  });

  it("adds the ticked monthly add-ons to the month", () => {
    expect(getMonthlyTotal(offer, offer.packages[2], ["POOP"])).toBe(2706);
    expect(getMonthlyTotal(offer, offer.packages[2], [])).toBe(2456);
  });

  it("has no total for a package we quote by hand", () => {
    expect(getMonthlyTotal(offer, make("XL", null), [])).toBeNull();
  });

  it("says the start day with its weekday", () => {
    expect(formatStartDate("2026-12-08")).toBe("Tuesday 8 December");
  });
});

describe("getOnceOffTotal", () => {
  const cleanUp: OfferAddOn = { ...poop, id: "CLEAN", perMonth: null, onceOff: 1842 };
  const withCleanUp = { ...offer, addOns: [poop, cleanUp] };
  it("adds only the once-off add-ons chosen, which the month leaves out", () => {
    expect(getOnceOffTotal(withCleanUp, ["POOP", "CLEAN"])).toBe(1842);
    expect(getMonthlyTotal(withCleanUp, withCleanUp.packages[0], ["POOP", "CLEAN"])).toBe(1990);
    expect(getOnceOffTotal(withCleanUp, ["POOP"])).toBe(0);
  });
});
