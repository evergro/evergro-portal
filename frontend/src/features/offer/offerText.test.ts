import { describe, expect, it } from "vitest";
import { isRewardInHeadline } from "./offerText";

describe("isRewardInHeadline", () => {
  it("finds the reward a headline already names", () => {
    expect(isRewardInHeadline("Your first cut is on us", "First cut free")).toBe(true);
    expect(isRewardInHeadline("15% off your first month", "15% off")).toBe(true);
  });

  it("keeps a reward the headline does not name", () => {
    expect(isRewardInHeadline("Spring is here", "15% off")).toBe(false);
    expect(isRewardInHeadline("A better lawn", "First cut free")).toBe(false);
    expect(isRewardInHeadline(null, "First cut free")).toBe(false);
    expect(isRewardInHeadline("Anything", "Free")).toBe(false);
  });
});
