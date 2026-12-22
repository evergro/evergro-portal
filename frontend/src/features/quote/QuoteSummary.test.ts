import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import QuoteSummary from "./QuoteSummary.vue";
import { getPayments, getTotals } from "./quoteTotals";
import type { SharedQuote, SharedQuoteLine } from "@/types";

const line = (id: string, amount: number, frequency: "monthly" | "once", isOptional = false): SharedQuoteLine => ({ id, name: id, description: "", qty: 1, amount, isOptional, choice: null, isCounted: true, frequency, beforeAfter: null });
const plan = (lines: SharedQuoteLine[]) => ({ kind: "plan", status: "open", pdfUrl: null, depositPercent: 50, depositThreshold: 5000, prepayPercent: 5, prepayMinimum: 5000, lines }) as unknown as SharedQuote;
const mountSummary = (quote: SharedQuote) => mount(QuoteSummary, { props: { quote, totals: getTotals(quote, []), inPortal: false } });

describe("QuoteSummary of a maintenance plan", () => {
  const slices = [line("package", 0, "monthly"), line("lawn", 1800, "monthly"), line("top-up", 405.4, "monthly")];

  it("reads the plan's whole total as the monthly amount and shows no once-off row", () => {
    const wrapper = mountSummary(plan(slices));
    expect(getTotals(plan(slices), [])).toMatchObject({ monthly: 2205.4, once: 0, total: 2205.4 });
    expect(wrapper.text()).toContain("Monthly");
    expect(wrapper.find('[data-testid="quote-once-off"]').exists()).toBe(false);
  });

  it("says an upgrade has nothing to pay today and a new price from the next billing date, not a first payment", () => {
    const wrapper = mountSummary({ ...plan(slices), isUpgrade: true });
    expect(wrapper.text()).toContain("New price each month");
    expect(wrapper.text()).toContain("starts from your next billing date");
    expect(wrapper.text()).not.toContain("First payment");
  });

  it("shows the once-off row only when an add-on is really once off", () => {
    const wrapper = mountSummary(plan([...slices, line("clean-up", 600, "once")]));
    expect(wrapper.find('[data-testid="quote-once-off"]').exists()).toBe(true);
  });

  it("takes no deposit on a plan, and a once-off quote over the threshold takes the deposit percent", () => {
    expect(getPayments(plan(slices) as never, 2205.4)).toMatchObject({ deposit: 0, prepay: 0, hasPrepay: false });
    expect(getPayments({ kind: "once", depositPercent: 50, depositThreshold: 5000, prepayPercent: 5, prepayMinimum: 5000 }, 6000)).toMatchObject({ deposit: 3000, isFullPayment: false });
  });
});
