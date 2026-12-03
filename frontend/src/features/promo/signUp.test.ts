import { describe, expect, it } from "vitest";
import { formatVisitDay, getSignUpError, getSuccessLines, type SignUpForm } from "./signUp";

const form: SignUpForm = { name: "Thandi Hand", phone: "082 555 0290", email: "thandi@example.com", password: "Green lawns 4 ever", startDate: "2026-12-08", consent: true, hasTerms: true, hasAcceptedTerms: true };

describe("the sign-up form rules (spec 029)", () => {
  it("accepts a complete form", () => expect(getSignUpError(form)).toBe(""));
  it("asks for each missing thing in the order of the form", () => {
    expect(getSignUpError({ ...form, name: " " })).toContain("name");
    expect(getSignUpError({ ...form, email: "thandi@" })).toContain("email");
    expect(getSignUpError({ ...form, password: "short" })).toContain("at least 8");
    expect(getSignUpError({ ...form, startDate: "" })).toContain("first visit");
    expect(getSignUpError({ ...form, consent: false })).toContain("tick the box");
    expect(getSignUpError({ ...form, hasAcceptedTerms: false })).toContain("terms");
  });
  it("needs no terms tick when the offer has no terms", () => expect(getSignUpError({ ...form, hasTerms: false, hasAcceptedTerms: false })).toBe(""));
});

describe("the success screen", () => {
  const signUp = { redirect: "/portal/account/payments/card?first=1", firstVisit: "2026-12-08", packageName: "Standard", frequency: "Weekly" as const, perMonth: 1928.4, onceOff: [], onceOffTotal: 0, payment: "service_day" as const, invoice: null, amountNow: 1 };
  it("names the day of the first visit", () => expect(formatVisitDay("2026-12-08")).toBe("Tuesday 8 December"));
  it("says the card pays, or that a pay link comes without one", () => {
    expect(getSuccessLines(signUp, true).join(" ")).toContain("Your card pays it");
    expect(getSuccessLines(signUp, false).join(" ")).toContain("link to pay");
    expect(getSuccessLines({ ...signUp, frequency: "Fortnightly" }, true)[0]).toContain("every two weeks");
  });
});
