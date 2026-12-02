import { afterEach, describe, expect, it, vi } from "vitest";
import { getStepAfterMeasure, getStepBeforeDetails } from "./usePromoFlow";
import { getNeighbourWhatsAppUrl, shareWithNeighbour } from "./waitlist";

describe("the step order (spec 027)", () => {
  it("a served pin goes measure, plan, details", () => {
    expect(getStepAfterMeasure(true)).toBe("plan");
    expect(getStepBeforeDetails(false)).toBe("plan");
  });
  it("an unserved pin skips the plan both ways", () => {
    expect(getStepAfterMeasure(false)).toBe("details");
    expect(getStepBeforeDetails(true)).toBe("measure");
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
