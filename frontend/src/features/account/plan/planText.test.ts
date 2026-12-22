import { describe, expect, it } from "vitest";
import { monthsText } from "./planText";

describe("plan text", () => {
  it("writes months in plain words", () => {
    expect(monthsText(1)).toBe("1 month");
    expect(monthsText(3)).toBe("3 months");
  });
});
