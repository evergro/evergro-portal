import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import type { HomeData, PaymentAlert } from "@/types";
import { getHomeAlert, getPaymentWords } from "./homeAlert";
import PaymentAlertCard from "./PaymentAlertCard.vue";

const payment: PaymentAlert = { reason: "declined", isCardDeclined: true, count: 1, invoice: "INV-1", amount: 1250, isByTransfer: false };
const everything = {
  paymentAlert: payment,
  isOnHold: true,
  notice: { id: "V1" },
  openQuote: { id: "Q1" },
  cardPrompt: { hasBillingDay: true },
  birthdayMonth: { month: "May", percent: 10 },
} as unknown as HomeData;

describe("one Home alert at a time", () => {
  it("shows them in order: payment, hold, visit notice, quote, save card, birthday", () => {
    const keys = ["paymentAlert", "isOnHold", "notice", "openQuote", "cardPrompt", "birthdayMonth"] as const;
    const names = ["payment", "hold", "notice", "quote", "card", "birthday"];
    const home: Record<string, unknown> = { ...everything };
    keys.forEach((key, index) => {
      expect(getHomeAlert(home as unknown as HomeData, false)).toBe(names[index]);
      home[key] = null;
    });
    expect(getHomeAlert(home as unknown as HomeData, false)).toBeNull();
  });

  it("passes over a save card prompt set aside with Not now", () => {
    const home = { cardPrompt: { hasBillingDay: true }, birthdayMonth: { month: "May", percent: 10 } } as unknown as HomeData;
    expect(getHomeAlert(home, true)).toBe("birthday");
  });
});

describe("the payment alert words", () => {
  it("says a declined card and opens the checkout for that invoice", () => {
    const words = getPaymentWords(payment, false);
    expect(words.title).toBe("Your payment did not go through");
    expect(words.body).toContain("Your card was declined for invoice INV-1");
    expect(words.body).toContain("250,00");
    expect(words.action).toBe("Fix payment");
    expect(words.to).toEqual({ path: "/portal/account/payments/checkout", query: { invoice: "INV-1" } });
  });

  it("says overdue, not declined, when nothing failed", () => {
    const words = getPaymentWords({ ...payment, reason: "overdue", isCardDeclined: false }, true);
    expect(words.title).toBe("Your invoice is overdue");
    expect(words.body).toContain("Your visits are on hold");
    expect(words.body).not.toContain("card");
    expect(words.action).toBe("Pay now");
  });

  it("names how many and opens the list", () => {
    const words = getPaymentWords({ ...payment, reason: "overdue", count: 2, invoice: null }, false);
    expect(words.title).toBe("You have 2 overdue invoices");
    expect(words.to).toEqual({ path: "/portal/account/payments/transactions" });
  });

  it("never mentions a card to an EFT payer", () => {
    const words = getPaymentWords({ ...payment, reason: "overdue", isCardDeclined: false, isByTransfer: true }, false);
    expect(`${words.title} ${words.body} ${words.action}`).not.toMatch(/card/i);
    expect(words.body).toContain("EFT");
    expect(words.action).toBe("View invoice");
  });

  it("renders the button", () => {
    const card = mount(PaymentAlertCard, { props: { alert: payment, isOnHold: false }, global: { stubs: { "router-link": { template: "<a><slot /></a>" } } } });
    expect(card.get('[data-testid="payment-alert-action"]').text()).toBe("Fix payment");
  });
});
