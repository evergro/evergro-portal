import { setConfig } from "frappe-ui";
import { describe, expect, it, vi } from "vitest";
import type { HomeData } from "@/types";
import { useHome } from "./useHome";

const home: HomeData = {
  firstName: "Eve",
  nextVisit: null,
  lastVisit: null,
  notice: null,
  checklist: { account: true, profile: false, property: false, contact: false, accessNotes: false, card: false, billingDay: false },
  isGuideShown: true,
  birthdayMonth: null, openQuote: null, isOnHold: false, cardPrompt: null, paymentAlert: null,
};

describe("useHome", () => {
  it("reads Home from get_home with GET", async () => {
    const fetcher = vi.fn().mockResolvedValue(home);
    setConfig("resourceFetcher", fetcher);

    const resource = useHome();
    await vi.waitFor(() => expect(resource.data).toEqual(home));

    expect(fetcher).toHaveBeenCalledOnce();
    expect(fetcher.mock.calls[0][0]).toMatchObject({ url: "portal.api.portal.get_home", method: "GET" });
  });
});
