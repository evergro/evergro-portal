import { describe, expect, it } from "vitest";
import { formatRand } from "./usePlan";

describe("usePlan helpers", () => {
  it("writes whole rand without cents and groups thousands", () => {
    expect(formatRand(100)).toBe("R100");
    expect(formatRand(1250)).toBe("R1 250");
    expect(formatRand(1250.5)).toBe("R1 250.50");
  });
});
