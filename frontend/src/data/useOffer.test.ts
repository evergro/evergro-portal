import { describe, expect, it } from "vitest";
import { formatEndsOn, getOfferContactUrl } from "./useOffer";

describe("useOffer", () => {
  const offer = { slug: "spring-special", name: "Spring special" };

  it("opens WhatsApp with the offer named", () => {
    const url = getOfferContactUrl(offer, { phone: "012 345 6789", whatsapp: "27123456789" });
    expect(url).toMatch(/^https:\/\/wa\.me\/27123456789\?text=/);
    expect(decodeURIComponent(url)).toContain("Spring special offer");
  });

  it("phones the office when there is no WhatsApp number", () => {
    expect(getOfferContactUrl(offer, { phone: "012 345 6789", whatsapp: "" })).toBe("tel:0123456789");
  });

  it("says when the offer ends, and nothing without a date", () => {
    expect(formatEndsOn("2026-12-31")).toBe("Ends 31 December 2026");
    expect(formatEndsOn(null)).toBe("");
  });
});
