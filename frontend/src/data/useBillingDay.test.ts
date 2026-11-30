import { setConfig } from "frappe-ui";
import { describe, expect, it, vi } from "vitest";
import type { BillingDay } from "@/types";
import { describePaymentDate, getOrdinal, useBillingDay } from "./useBillingDay";

describe("useBillingDay", () => {
  it("reads the day from get_billing_day with GET", async () => {
    const state: BillingDay = { day: 25, canChange: true, reason: null, nextChangeOn: null };
    const fetcher = vi.fn().mockResolvedValue(state);
    setConfig("resourceFetcher", fetcher);

    const resource = useBillingDay();
    await vi.waitFor(() => expect(resource.data).toEqual(state));

    expect(fetcher.mock.calls[0][0]).toMatchObject({ url: "portal.api.portal.get_billing_day", method: "GET" });
  });
});

describe("describePaymentDate", () => {
  it("writes the day with its ordinal", () => {
    expect([1, 2, 3, 4, 11, 12, 13, 21, 22, 23, 25, 28].map(getOrdinal)).toEqual([
      "1st", "2nd", "3rd", "4th", "11th", "12th", "13th", "21st", "22nd", "23rd", "25th", "28th",
    ]);
    expect(describePaymentDate(25)).toBe("The 25th of every month");
  });

  it("says when each invoice is made without a day", () => {
    expect(describePaymentDate(null)).toBe("When each invoice is made");
  });
});
