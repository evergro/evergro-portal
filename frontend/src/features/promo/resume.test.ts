import { describe, expect, it } from "vitest";
import { applyResume, getResumeToken } from "./resume";
import { hasContactDetails, usePromoFlow } from "./usePromoFlow";

const prefill = {
  name: "Thandi Nkosi",
  email: "t@example.com",
  phone: "0821234567",
  street: "4 Jacaranda Street",
  suburb: "Linden",
  city: "Johannesburg",
  postalCode: "2195",
  pin: { lat: -26.14, lng: 27.99 },
  shapes: [{ type: "grass", path: [{ lat: -26.14, lng: 27.99 }] }],
};

describe("opening the offer from the area-open link (spec 061)", () => {
  it("fills the name, phone, email, address, pin and drawn shapes so the plan can open", () => {
    const { state, reset } = usePromoFlow();
    reset();
    state.isWaitlisted = true;
    applyResume(state, prefill as never);
    expect(state.street).toBe("4 Jacaranda Street");
    expect(state.pin).toEqual(prefill.pin);
    expect(state.shapes).toHaveLength(1);
    expect(state.details).toEqual({ name: "Thandi Nkosi", email: "t@example.com", phone: "0821234567" });
    expect(hasContactDetails(state)).toBe(true);
    expect(state.isWaitlisted).toBe(false);
  });
  it("reads a text token and nothing else from the address", () => {
    expect(getResumeToken({ resume: "abc" })).toBe("abc");
    expect(getResumeToken({ resume: ["a", "b"] })).toBe("");
    expect(getResumeToken({})).toBe("");
    expect(getResumeToken({ resume: "x".repeat(300) })).toHaveLength(100);
  });
});
