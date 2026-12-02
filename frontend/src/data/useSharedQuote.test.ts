import { describe, expect, it } from "vitest";
import { getQuoteTotal } from "./useSharedQuote";

const quote = {
  total: 1000,
  lines: [
    { id: "a", description: "Clear the garden", qty: 1, amount: 1000, isOptional: false },
    { id: "b", description: "Extra 200", qty: 1, amount: 200, isOptional: true },
    { id: "c", description: "Extra 300", qty: 1, amount: 300, isOptional: true },
  ],
};

describe("getQuoteTotal", () => {
  it("leaves the optional lines out until they are ticked", () => {
    expect(getQuoteTotal(quote, [])).toBe(1000);
    expect(getQuoteTotal(quote, ["b"])).toBe(1200);
    expect(getQuoteTotal(quote, ["b", "c"])).toBe(1500);
  });

  it("never adds a required line twice", () => {
    expect(getQuoteTotal(quote, ["a"])).toBe(1000);
  });
});
