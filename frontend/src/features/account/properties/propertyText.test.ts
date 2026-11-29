import { describe, expect, it } from "vitest";
import type { PropertyPlan } from "@/types";
import { getPlanNeedingPayment, getStatusLabel, splitAddress } from "./propertyText";

const plan = (status: PropertyPlan["status"]): PropertyPlan => ({ id: status, name: "Weekly", frequency: "Weekly", status });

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
