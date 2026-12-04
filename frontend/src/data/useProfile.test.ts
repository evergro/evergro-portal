import { setConfig } from "frappe-ui";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { Customer } from "@/types";

const eve: Customer = {
  name: "Eve Tester",
  firstName: "Eve",
  customerName: "Eve Gardens",
  email: "eve@example.com",
  phone: "",
  birthday: "",
  since: "November 2026",
  avatar: "ET",
  image: null,
};

describe("useProfile", () => {
  beforeEach(() => vi.resetModules());

  it("reads the profile from get_profile with GET and shares one resource", async () => {
    const fetcher = vi.fn().mockResolvedValue(eve);
    setConfig("resourceFetcher", fetcher);
    const { useProfile } = await import("./useProfile");

    const header = useProfile();
    const account = useProfile();
    await vi.waitFor(() => expect(header.data).toEqual(eve));

    expect(account).toBe(header);
    expect(fetcher).toHaveBeenCalledOnce();
    expect(fetcher.mock.calls[0][0]).toMatchObject({ url: "portal.api.portal.get_profile", method: "GET" });
  });
});

describe("getLatestBirthday", () => {
  it("is yesterday, across a month end", async () => {
    const { getLatestBirthday } = await import("./useProfile");
    expect(getLatestBirthday(new Date(2026, 11, 1, 9))).toBe("2026-11-30");
  });
});
