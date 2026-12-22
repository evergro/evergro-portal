import { describe, expect, it } from "vitest";
import { formatLineAmount, formatMoney } from "./useQuote";

describe("quote amounts", () => {
  it("shows a line with no price as Included, never as R0,00", () => {
    expect(formatLineAmount(0)).toBe("Included");
    expect(formatLineAmount(640)).toBe(formatMoney(640));
  });
});
