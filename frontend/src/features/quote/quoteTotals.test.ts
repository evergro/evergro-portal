import { describe, expect, it } from "vitest";
import type { SharedQuoteLine } from "@/types";
import { getChoiceId, getPayments, getPrepayWarning, getQuoteForChoice, getRecommendedChoice, getShownQuote, getTotals } from "./quoteTotals";

const line = (id: string, amount: number, isOptional = false, frequency: "monthly" | "once" = "once"): SharedQuoteLine => ({ id, name: id, description: "", qty: 1, amount, isOptional, choice: null, isCounted: true, frequency, beforeAfter: null });
const terms = { kind: "once" as const, depositPercent: 50, depositThreshold: 5000, prepayPercent: 5, prepayMinimum: 5000 };

describe("getTotals", () => {
  const quote = { lines: [line("plan", 800, false, "monthly"), line("clean", 1000), line("extra", 200, true)] };

  it("leaves an optional line out until it is added", () => {
    expect(getTotals(quote, []).total).toBe(1800);
    expect(getTotals(quote, ["extra"])).toMatchObject({ total: 2000, monthly: 800, once: 1200 });
  });

  it("never adds a required line twice", () => {
    expect(getTotals(quote, ["clean"]).total).toBe(1800);
  });
});

describe("getPayments", () => {
  it("offers Pre-pay only above the minimum", () => {
    expect(getPayments(terms, 5000)).toMatchObject({ hasPrepay: false, deposit: 5000 });
    expect(getPayments(terms, 6000)).toMatchObject({ hasPrepay: true, deposit: 3000, prepay: 5700, saving: 300 });
  });

  it("takes the whole amount at or under the threshold and the deposit above it", () => {
    expect(getPayments(terms, 5000)).toMatchObject({ deposit: 5000, isFullPayment: true });
    expect(getPayments(terms, 5000.5)).toMatchObject({ deposit: 2500.25, isFullPayment: false });
    expect(getPayments(terms, 1200)).toMatchObject({ deposit: 1200, isFullPayment: true });
  });

  it("takes nothing now for a monthly plan", () => {
    expect(getPayments({ ...terms, kind: "plan" }, 9000)).toMatchObject({ deposit: 0, hasPrepay: false, isFullPayment: false });
  });
});

describe("getShownQuote", () => {
  it("shows a quote as accepted as soon as it was accepted, before it is fetched again", () => {
    expect(getShownQuote({ status: "open" as const, lines: [] }, { next: "deposit", url: "/paystack-checkout/x" }).status).toBe("accepted");
    expect(getShownQuote({ status: "open" as const, lines: [] }, null).status).toBe("open");
  });

  it("keeps only the extras that were added, as part of the accepted quote (spec 052)", () => {
    const quote = { status: "open" as const, lines: [line("clean", 1000), line("taken", 200, true), line("left", 300, true)] };
    const shown = getShownQuote(quote, { next: "deposit" }, ["taken"]);
    expect(shown.lines.map((item) => [item.id, item.isOptional])).toEqual([["clean", false], ["taken", false]]);
    expect(getTotals(shown, []).total).toBe(1200);
  });
});

describe("getPrepayWarning", () => {
  it("names the days to pay, and says nothing when the discount never falls away", () => {
    expect(getPrepayWarning(7)).toBe("The discount falls away if unpaid after 7 days.");
    expect(getPrepayWarning(1)).toBe("The discount falls away if unpaid after 1 day.");
    expect(getPrepayWarning(0)).toBe("");
  });
});

describe("plan options on a quote (spec 061)", () => {
  const option = (id: string, packageId: string, frequency: "Weekly" | "Fortnightly", perMonth: number, isRecommended = false) => ({ id, group: "plan", packageId, label: packageId, frequency, perMonth, isRecommended });
  const choices = [option("plan:S:Weekly", "S", "Weekly", 800, true), option("plan:P:Weekly", "P", "Weekly", 1500), option("plan:P:Fortnightly", "P", "Fortnightly", 800)];
  const inPlan = (id: string, amount: number, choice: string | null) => ({ ...line(id, amount, false, "monthly"), choice });
  const quote = { choices, total: 800, lines: [inPlan("s", 800, "plan:S:Weekly"), inPlan("p1", 1000, "plan:P:Weekly"), inPlan("p2", 500, "plan:P:Weekly"), inPlan("pf", 800, "plan:P:Fortnightly"), inPlan("addon", 100, null)] };

  it("opens on the recommended plan", () => {
    expect(getRecommendedChoice(choices)).toBe("plan:S:Weekly");
    expect(getRecommendedChoice([])).toBeNull();
  });

  it("shows the lines of the picked plan and the lines every plan shares, and recalculates the total", () => {
    const shown = getQuoteForChoice(quote, "plan:P:Weekly");
    expect(shown.lines.map((item) => item.id)).toEqual(["p1", "p2", "addon"]);
    expect(shown.total).toBe(1600);
    expect(getTotals(shown, []).monthly).toBe(1600);
  });

  it("leaves a quote without options as it is", () => {
    const plain = { choices: [], total: 5, lines: [line("a", 5)] };
    expect(getQuoteForChoice(plain, null)).toBe(plain);
  });

  it("finds the option for a package at a frequency, and none that is not on the quote", () => {
    expect(getChoiceId(choices, "P", "Fortnightly")).toBe("plan:P:Fortnightly");
    expect(getChoiceId(choices, "S", "Fortnightly")).toBeNull();
  });
});
