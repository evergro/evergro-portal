import { describe, expect, it } from "vitest";
import { formatVisitDay, getContactError, getStartError, getSuccessLines } from "./signUp";

const contact = { name: "Thandi Hand", phone: "082 555 0290", email: "thandi@example.com", consent: true };
const start = { password: "Green lawns 4 ever", startDate: "2026-12-08", hasTerms: true, hasAcceptedTerms: true };

describe("the details step (spec 048)", () => {
  it("accepts complete details", () => expect(getContactError(contact)).toBe(""));
  it("asks for each missing thing in the order of the form", () => {
    expect(getContactError({ ...contact, name: " " })).toContain("name");
    expect(getContactError({ ...contact, phone: "" })).toContain("mobile");
    expect(getContactError({ ...contact, email: "thandi@" })).toContain("email");
    expect(getContactError({ ...contact, consent: false })).toContain("tick the box");
  });
});

describe("Start your plan (spec 048)", () => {
  it("accepts a complete form", () => expect(getStartError(start)).toBe(""));
  it("asks for each missing thing in the order of the form", () => {
    expect(getStartError({ ...start, password: "short" })).toContain("at least 8");
    expect(getStartError({ ...start, startDate: "" })).toContain("first visit");
    expect(getStartError({ ...start, hasAcceptedTerms: false })).toContain("terms");
  });
  it("needs no terms tick when the offer has no terms", () => expect(getStartError({ ...start, hasTerms: false, hasAcceptedTerms: false })).toBe(""));
});

describe("the success screen", () => {
  const signUp = { redirect: "/portal/account/payments/card?first=1", firstVisit: "2026-12-08", packageName: "Standard", frequency: "Weekly" as const, perMonth: 1928.4, onceOff: [], onceOffTotal: 0, payment: "service_day" as const, invoice: null, amountNow: 1 };
  it("names the day of the first visit", () => expect(formatVisitDay("2026-12-08")).toBe("Tuesday 8 December"));
  it("says the card pays, or that no visit is booked without one", () => {
    expect(getSuccessLines(signUp, true).join(" ")).toContain("Your card pays it");
    expect(getSuccessLines(signUp, false).join(" ")).toContain("No visit is booked");
    expect(getSuccessLines({ ...signUp, frequency: "Fortnightly" }, true)[0]).toContain("every two weeks");
  });
});
