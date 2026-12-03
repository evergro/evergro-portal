import { describe, expect, it } from "vitest";
import { formatRand } from "./useOfferFlow";

describe("formatRand", () => {
  it("shows cents only when there are some", () => {
    expect(formatRand(1740)).toBe("R1 740");
    expect(formatRand(478.5)).toContain("478,50");
  });

  it("always shows cents when asked, as a quote does", () => {
    expect(formatRand(1000, true)).toMatch(/^R1\s000,00$/);
  });
});
