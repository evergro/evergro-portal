import { describe, expect, it } from "vitest";
import { getFriendBadgeClass, getFriendNote, getRemainingFriends } from "./useReferral";

describe("referral helpers", () => {
  it("counts the friends still needed for the most discount", () => {
    expect(getRemainingFriends({ percentPerFriend: 10, maxPercent: 100, currentPercent: 30 })).toBe(7);
    expect(getRemainingFriends({ percentPerFriend: 10, maxPercent: 100, currentPercent: 100 })).toBe(0);
  });

  it("does not divide by a zero percent", () => {
    expect(getRemainingFriends({ percentPerFriend: 0, maxPercent: 100, currentPercent: 0 })).toBe(0);
  });

  it("explains a paused friend", () => {
    expect(getFriendNote("Paused")).toContain("overdue");
  });

  it("colours only an active friend green", () => {
    expect(getFriendBadgeClass("Active")).toContain("emerald");
    expect(getFriendBadgeClass("Ended")).not.toContain("emerald");
  });
});
