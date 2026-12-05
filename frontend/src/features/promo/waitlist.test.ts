import { afterEach, describe, expect, it, vi } from "vitest";
import { getJourneyProgress, getOfferRequest, hasContactDetails, usePromoFlow } from "./usePromoFlow";
import { getNeighbourWhatsAppUrl, shareWithNeighbour } from "./waitlist";

describe("the step order (spec 048)", () => {
  it("puts the details before the plan and Start your plan after it", () => {
    expect(getJourneyProgress("details")).toBeLessThan(getJourneyProgress("plan"));
    expect(getJourneyProgress("plan")).toBeLessThan(getJourneyProgress("start"));
    expect(getJourneyProgress("done")).toBe(1);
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
