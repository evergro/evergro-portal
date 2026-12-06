import { afterEach, describe, expect, it, vi } from "vitest";
import { getJourneyProgress, getOfferRequest, hasContactDetails, usePromoFlow } from "./usePromoFlow";
import { getNeighbourWhatsAppUrl, shareWithNeighbour } from "./waitlist";

describe("the step order (spec 048)", () => {
  it("counts only the steps before the price, each the same length and the last nearly full (spec 052)", () => {
    const steps = [
      getJourneyProgress("address", 8),
      ...Array.from({ length: 8 }, (_, index) => getJourneyProgress("questions", 8, index)),
      getJourneyProgress("measure", 8),
      getJourneyProgress("details", 8),
    ];
    for (let index = 1; index < steps.length; index++) expect(steps[index] - steps[index - 1]).toBeCloseTo(1 / 12);
    expect(steps.at(-1)).toBeCloseTo(11 / 12);
    // The last answer moves the bar to where the drawing starts
    expect(getJourneyProgress("questions", 8, 8)).toBe(getJourneyProgress("measure", 8));
    expect(getJourneyProgress("details", 2)).toBeCloseTo(5 / 6);
    expect(getJourneyProgress("details", 0)).toBeCloseTo(4 / 5);
    expect(getJourneyProgress("address", null)).toBe(0);
  });
  it("needs the name, mobile, email and the consent tick before the price", () => {
    const details = { name: "Thandi", phone: "082 555 0290", email: "t@example.com" };
    expect(hasContactDetails({ details, consent: true })).toBe(true);
    expect(hasContactDetails({ details, consent: false })).toBe(false);
    expect(hasContactDetails({ details: { ...details, email: " " }, consent: true })).toBe(false);
  });
  it("sends consent only when ticked, and no package for the waitlist", () => {
    const { state } = usePromoFlow();
    Object.assign(state, { packageId: "PKG-STANDARD", addOns: ["X"], isWaitlisted: true, consent: false });
    const waitlist = getOfferRequest(state, "summer", null, false);
    expect(JSON.parse(waitlist.details).consent).toBe(0);
    expect(JSON.parse(waitlist.selection)).toMatchObject({ package: null, add_ons: [], start_date: null });
    Object.assign(state, { isWaitlisted: false, consent: true, startDate: "2026-12-09" });
    const signUp = getOfferRequest(state, "summer", "v1", true);
    expect(JSON.parse(signUp.details).consent).toBe(1);
    expect(JSON.parse(signUp.selection)).toMatchObject({ package: "PKG-STANDARD", add_ons: ["X"], start_date: "2026-12-09", terms_version: "v1" });
  });
});

describe("shareWithNeighbour", () => {
  afterEach(() => vi.unstubAllGlobals());
  it("opens WhatsApp with the offer link where there is no share sheet", async () => {
    vi.stubGlobal("navigator", {});
    const open = vi.fn();
    await shareWithNeighbour("https://example.com/offer/abc", open);
    expect(open).toHaveBeenCalledWith(getNeighbourWhatsAppUrl("https://example.com/offer/abc"));
    expect(decodeURIComponent(open.mock.calls[0][0])).toContain("https://example.com/offer/abc");
  });
  it("uses the share sheet and does nothing more when the visitor cancels", async () => {
    const share = vi.fn().mockRejectedValue(new DOMException("no", "AbortError"));
    vi.stubGlobal("navigator", { share });
    const open = vi.fn();
    await shareWithNeighbour("https://example.com/offer/abc", open);
    expect(share).toHaveBeenCalled();
    expect(open).not.toHaveBeenCalled();
  });
});
