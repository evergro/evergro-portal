import { describe, expect, it } from "vitest";
import { formatRand, getPlanQuery } from "./usePlan";

describe("usePlan helpers", () => {
  it("writes whole rand without cents and groups thousands", () => {
    expect(formatRand(100)).toBe("R100");
    expect(formatRand(1250)).toBe("R1 250");
    expect(formatRand(1250.5)).toBe("R1 250.50");
  });

  it("reads the plan from the address and nothing else", () => {
    expect(getPlanQuery({ query: { plan: "ACC-SUB-1" } })).toBe("ACC-SUB-1");
    expect(getPlanQuery({ query: { plan: ["a", "b"] } })).toBe("");
    expect(getPlanQuery({ query: {} })).toBe("");
  });
});
