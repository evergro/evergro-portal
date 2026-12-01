import { setConfig } from "frappe-ui";
import { afterEach, describe, expect, it, vi } from "vitest";
import { getFriendBadgeClass, getFriendNote, getRemainingFriends, shareReferral, useReferral } from "./useReferral";

const summary = { url: "evergro.co.za/refer/EVE123", code: "EVE123" };

afterEach(() => vi.unstubAllGlobals());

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

describe("useReferral", () => {
  it("reads with POST, because the first read saves the code", () => {
    const fetcher = vi.fn().mockResolvedValue({});
    setConfig("resourceFetcher", fetcher);
    useReferral();
    expect(fetcher.mock.calls[0][0]).toMatchObject({ url: "portal.api.portal.get_referral", method: "POST" });
  });
});

describe("shareReferral", () => {
  it("opens the share sheet with a title, a message and the link", async () => {
    const share = vi.fn().mockResolvedValue(undefined);
    vi.stubGlobal("navigator", { share });
    expect(await shareReferral(summary)).toBe("shared");
    expect(share).toHaveBeenCalledWith(expect.objectContaining({ title: "Evergro Landscapers", url: "https://evergro.co.za/refer/EVE123", text: expect.stringContaining("EVE123") }));
  });

  it("is quiet when the person closes the sheet", async () => {
    vi.stubGlobal("navigator", { share: vi.fn().mockRejectedValue(new DOMException("closed", "AbortError")) });
    expect(await shareReferral(summary)).toBe("cancelled");
  });

  it("copies the link when there is no share sheet", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    vi.stubGlobal("navigator", { clipboard: { writeText } });
    expect(await shareReferral(summary)).toBe("copied");
    expect(writeText).toHaveBeenCalledWith("https://evergro.co.za/refer/EVE123");
  });
});
