import { describe, expect, it } from "vitest";
import { getStars } from "./useGoogleRating";

describe("getStars", () => {
  it("rounds to whole stars out of five", () => {
    expect(getStars(4.8)).toBe("★★★★★");
    expect(getStars(4.4)).toBe("★★★★☆");
  });
});
