import { setConfig } from "frappe-ui";
import { describe, expect, it, vi } from "vitest";
import type { BillingDay } from "@/types";
import { describeBillingDay, describePaymentDate, getBillingDayFromDate, getNextBillingDate, getOrdinal, getTomorrow, useBillingDay, useUpdateBillingDay } from "./useBillingDay";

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

describe("useUpdateBillingDay", () => {
  it("posts the chosen day to update_billing_day", async () => {
    const state: BillingDay = { day: 12, canChange: false, reason: "later", nextChangeOn: "2026-12-30" };
    const fetcher = vi.fn().mockResolvedValue(state);
    setConfig("resourceFetcher", fetcher);

    const resource = useUpdateBillingDay();
    await resource.submit({ day: 12 });

    expect(fetcher.mock.calls[0][0]).toMatchObject({ url: "portal.api.portal.update_billing_day", method: "POST", params: { day: 12 } });
    expect(resource.data).toEqual(state);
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

describe("getBillingDayFromDate", () => {
  it("keeps the 1st to the 28th", () => {
    expect(["2026-12-01", "2026-12-15", "2026-02-28"].map(getBillingDayFromDate)).toEqual([1, 15, 28]);
  });

  it("makes the 29th, 30th and 31st the end of the month", () => {
    expect(["2028-02-29", "2026-12-30", "2026-12-31"].map(getBillingDayFromDate)).toEqual([31, 31, 31]);
  });

  it("says the last day of every month for the end of month", () => {
    expect(describePaymentDate(31)).toBe("The last day of every month");
  });
});

describe("getTomorrow", () => {
  it("is the next day, across a month and a year", () => {
    expect(getTomorrow(new Date(2026, 11, 31, 23, 30))).toBe("2027-01-01");
    expect(getTomorrow(new Date(2028, 1, 28, 8, 0))).toBe("2028-02-29");
  });
});

describe("getNextBillingDate", () => {
  it("is this month when the day has not passed, today included", () => {
    expect(getNextBillingDate(15, new Date(2026, 11, 1))).toBe("2026-12-15");
    expect(getNextBillingDate(15, new Date(2026, 11, 15))).toBe("2026-12-15");
  });

  it("is next month when the day has passed, across a year", () => {
    expect(getNextBillingDate(15, new Date(2026, 11, 16))).toBe("2027-01-15");
  });

  it("is the last day of the month for end of month", () => {
    expect(getNextBillingDate(31, new Date(2026, 10, 30))).toBe("2026-11-30");
    expect(getNextBillingDate(31, new Date(2027, 1, 10))).toBe("2027-02-28");
    expect(getNextBillingDate(31, new Date(2028, 1, 29))).toBe("2028-02-29");
  });
});

describe("describeBillingDay", () => {
  it("words the day with its ordinal", () => {
    expect([1, 2, 3, 11, 15, 22, 28].map(describeBillingDay)).toEqual([
      "1st of the month",
      "2nd of the month",
      "3rd of the month",
      "11th of the month",
      "15th of the month",
      "22nd of the month",
      "28th of the month",
    ]);
  });

  it("calls the stored 31 the last day of the month", () => {
    expect(describeBillingDay(31)).toBe("Last day of the month");
  });
});
