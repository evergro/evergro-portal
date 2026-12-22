import { describe, expect, it } from "vitest";
import type { PropertyPlan } from "@/types";
import { getPlanFrequency, getPlanNeedingPayment, getStatusLabel, splitAddress } from "./propertyText";

const plan = (status: PropertyPlan["status"]): PropertyPlan => ({ id: status, name: "Weekly", frequency: "Weekly", status, subscription: "ACC-SUB-1", isEnding: false, endsOnText: null, pause: null, pendingChangeText: null, canUpgrade: false });

describe("propertyText", () => {
  it("splits the street from the suburb or city", () => {
    expect(splitAddress("66 HF Verwoerd St, Heidelberg")).toEqual({ street: "66 HF Verwoerd St", area: "Heidelberg" });
    expect(splitAddress("8 Oxford Road")).toEqual({ street: "8 Oxford Road", area: "" });
  });

  it("names the statuses in the customer's words", () => {
    expect(getStatusLabel("Past Due Date")).toBe("Payment overdue");
    expect(getStatusLabel("Trialling")).toBe("Trial");
  });

  it("finds an unpaid or overdue plan, and none when all are paid up", () => {
    expect(getPlanNeedingPayment([plan("Active"), plan("Unpaid")])?.status).toBe("Unpaid");
    expect(getPlanNeedingPayment([plan("Active"), plan("Past Due Date")])?.status).toBe("Past Due Date");
    expect(getPlanNeedingPayment([plan("Active"), plan("Trialling")])).toBeUndefined();
  });
});

describe("getPlanFrequency", () => {
  it("hides how often when the plan's name says it already", () => {
    expect(getPlanFrequency({ name: "Essential package, weekly", frequency: "Weekly" })).toBeNull();
    expect(getPlanFrequency({ name: "Weekly Dog Poop Scoop - Monthly Add-On", frequency: "Monthly" })).toBeNull();
    expect(getPlanFrequency({ name: "Standard Yard Maintenance - Biweekly", frequency: "Every 2 weeks" })).toBeNull();
  });

  it("shows it when the name does not", () => {
    expect(getPlanFrequency({ name: "Lawn care", frequency: "Fortnightly" })).toBe("Fortnightly");
    expect(getPlanFrequency({ name: "Lawn care", frequency: null })).toBeNull();
  });
});
