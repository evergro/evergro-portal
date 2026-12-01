import { describe, expect, it } from "vitest";
import type { OfferFlow } from "@/types";
import { formatRand, getMeasureTypes } from "./useOfferFlow";

const flow = {
  offer: { slug: "x", isActive: true },
  questions: [
    { key: "paving", title: "", why: "", answers: [{ key: "yes", label: "", hint: "", measure: "paving" }, { key: "no", label: "", hint: "", measure: null }] },
    { key: "beds", title: "", why: "", answers: [{ key: "yes", label: "", hint: "", measure: "beds" }] },
  ],
} as OfferFlow;

describe("getMeasureTypes", () => {
  it("always asks for grass", () => expect(getMeasureTypes(flow, {})).toEqual(["grass"]));
  it("adds the areas the answers ask for, in the map's order", () => expect(getMeasureTypes(flow, { beds: "yes", paving: "yes" })).toEqual(["grass", "paving", "beds"]));
  it("ignores an answer that asks for nothing", () => expect(getMeasureTypes(flow, { paving: "no" })).toEqual(["grass"]));
  it("works before the questions load", () => expect(getMeasureTypes(undefined, { beds: "yes" })).toEqual(["grass"]));
});

describe("formatRand", () => {
  it("shows cents only when there are some", () => {
    expect(formatRand(1740)).toBe("R1 740");
    expect(formatRand(478.5)).toContain("478,50");
  });
});
