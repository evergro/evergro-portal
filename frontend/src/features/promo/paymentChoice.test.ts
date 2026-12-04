import { describe, expect, it } from "vitest";
import type { OfferSignUp, PaymentChoices } from "@/types";
import { formatRand } from "@/data/useOfferFlow";
import { formatLaterDate, getChoiceText, getPaidLines } from "./paymentChoice";

const choices: PaymentChoices = {
  perMonth: 1928.4,
  onceOffTotal: 0,
  annualPercent: 10,
  choices: [
    { id: "service_day", amountNow: 1, saving: 0 },
    { id: "month", amountNow: 1446, saving: 0 },
    { id: "year", amountNow: 19526, saving: 2133 },
  ],
};
const signUp: OfferSignUp = {
  redirect: "/portal/account/payments/checkout?invoice=SINV-1&first=1",
  firstVisit: "2026-12-08",
  packageName: "Standard",
  frequency: "Weekly",
  perMonth: 1928.4,
  onceOff: [],
  onceOffTotal: 0,
  payment: "year",
  invoice: "SINV-1",
  amountNow: 19526,
};

describe("payment choices", () => {
  it("names each choice with what it charges now", () => {
    const [serviceDay, month, year] = choices.choices.map((choice) => getChoiceText(choice, choices));
    expect(serviceDay.amount).toBe("R1 now");
    expect(serviceDay.detail).toContain(`${formatRand(1928.4)} a month`);
    expect(month.amount).toBe(`${formatRand(1446)} now`);
    // Less than the monthly price only because of the offer: the card says so, and what comes after
    expect(month.detail).toBe(`Your first month with this offer's discount, paid today. After that your card pays ${formatRand(1928.4)} a month on your billing day.`);
    expect(year).toMatchObject({ amount: `${formatRand(19526)} now`, badge: "10% off" });
    expect(year.detail).toContain(`You save ${formatRand(2133)}`);
  });

  it("says nothing of a discount when the first month costs the full price", () => {
    const full = { ...choices, choices: [{ id: "month" as const, amountNow: 1928.4, saving: 0 }] };
    expect(getChoiceText(full.choices[0], full).detail).toBe(`Your first month, paid today. After that your card pays ${formatRand(1928.4)} a month on your billing day.`);
  });

  it("moves a billing date to the last day of a shorter month", () => {
    expect(formatLaterDate("2027-01-31", 1)).toBe("28 February 2027");
    expect(formatLaterDate("2026-12-08", 12)).toBe("8 December 2027");
  });

  it("says what was paid and when the next invoice comes", () => {
    expect(getPaidLines(signUp, true)).toEqual([
      "Your Standard plan starts on Tuesday 8 December, then every week on the same day.",
      `You paid ${formatRand(19526)} for your first year. We email your receipt.`,
      "Your next invoice comes on 8 December 2027, and your card pays it on your billing day.",
    ]);
    expect(getPaidLines({ ...signUp, payment: "month", onceOffTotal: 450 }, false).slice(1)).toEqual([
      `Your invoice for ${formatRand(19526)} is due on Tuesday 8 December. Pay it in the portal before then.`,
      "Your next invoice comes on 8 January 2027, and your card pays it on your billing day.",
      `Your once-off clean-up (${formatRand(450)}) is charged to your card on Tuesday 8 December.`,
    ]);
  });
});
