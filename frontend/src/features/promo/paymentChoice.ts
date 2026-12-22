import { formatRand } from "@/data/useOfferFlow";
import type { OfferSignUp, PaymentChoice, PaymentChoices, YearWorking } from "@/types";
import { formatVisitDay } from "./signUp";

// The three ways to pay on Start your plan (spec 043). Every amount comes from the server; this only words them.
export interface ChoiceText {
  title: string;
  amount: string;
  detail: string;
  badge: string;
  // How a year upfront is worked out, line by line (spec 048)
  working: WorkingLine[];
}
export type WorkingLine = { label: string; amount: string; isTotal?: boolean };

export function getChoiceText(choice: PaymentChoice, choices: PaymentChoices): ChoiceText {
  const now = `${formatRand(choice.amountNow)} now`;
  if (choice.id === "month") {
    // The owner's words (spec 048): "R600 now (1st cut R140 FREE)" when the free first cut is the offer's discount
    const amount = choices.firstCutFree > 0 ? `${now} (1st cut ${formatRand(choices.firstCutFree)} FREE)` : now;
    // The offer's deal comes off the first invoice, so a first month below the monthly price says why
    const first = choices.firstCutFree > 0 ? "Your first month with your first cut free" : choice.amountNow < choices.perMonth ? "Your first month with this offer's discount" : "Your first month";
    return { title: "Pay this month now", amount, badge: "", working: [], detail: `${first}, paid today. After that your card pays ${formatRand(choices.perMonth)} a month on your billing day.` };
  }
  if (choice.id === "year") {
    // Without a discount set there is nothing to boast about, so the card says only what it is
    const hasDiscount = choices.annualPercent > 0 && choice.saving > 0;
    const discount = hasDiscount ? `. You save ${formatRand(choice.saving)}` : "";
    return { title: "Pre-pay a year", amount: now, badge: hasDiscount ? `${choices.annualPercent}% off` : "", working: getYearWorking(choices.yearWorking, choices.annualPercent, choice.amountNow), detail: `Twelve months in one payment${discount}. Your card pays again in a year.` };
  }
  return {
    title: "Pay on the service day",
    amount: now,
    badge: "",
    working: [],
    detail: `${formatRand(choice.amountNow)} saves your card. Your card pays ${formatRand(choices.perMonth)} a month on your billing day, from your first visit.`,
  };
}

// "12 × R740 = R8 880, less 10% R888, less your free 1st cut R140, you pay R7 852": the invoice's own numbers (spec 048)
export function getYearWorking(working: YearWorking | undefined, annualPercent: number, amountNow: number): WorkingLine[] {
  if (!working) return [];
  const lines: WorkingLine[] = [{ label: `${working.months} × ${formatRand(working.perMonth)}`, amount: formatRand(working.total) }];
  if (working.annualDiscount > 0) lines.push({ label: `Less ${annualPercent}%`, amount: `−${formatRand(working.annualDiscount)}` });
  if (working.offerDiscount > 0) lines.push({ label: working.isFreeCut ? "Less your free 1st cut" : "Less this offer's discount", amount: `−${formatRand(working.offerDiscount)}` });
  if (Math.abs(working.rounding) >= 0.01) lines.push({ label: "Rounded to the rand", amount: `${working.rounding > 0 ? "+" : "−"}${formatRand(Math.abs(working.rounding))}` });
  lines.push({ label: "You pay now", amount: formatRand(amountNow), isTotal: true });
  return lines;
}

// "8 January 2028": a billing date, which is not a visit day, so no weekday
export function formatLaterDate(isoDate: string, monthsLater: number): string {
  const date = new Date(`${isoDate}T00:00:00`);
  const day = date.getDate();
  date.setDate(1);
  date.setMonth(date.getMonth() + monthsLater);
  const lastDay = new Date(date.getFullYear(), date.getMonth() + 1, 0).getDate();
  date.setDate(Math.min(day, lastDay));
  return `${date.getDate()} ${date.toLocaleDateString("en-GB", { month: "long" })} ${date.getFullYear()}`;
}

// What happens after a sign-up that paid now, or meant to (spec 043). The card check keeps spec 029's lines
export function getPaidLines(signUp: OfferSignUp, isPaid: boolean): string[] {
  const day = formatVisitDay(signUp.firstVisit);
  const isYear = signUp.payment === "year";
  const period = isYear ? "year" : "month";
  const next = formatLaterDate(signUp.firstVisit, isYear ? 12 : 1);
  const visits = signUp.frequency === "Fortnightly" ? "every two weeks" : "every week";
  const lines = [
    `Your ${signUp.packageName} plan starts on ${day}, then ${visits} on the same day.`,
    isPaid
      ? `You paid ${formatRand(signUp.amountNow)} for your first ${period}. We email your receipt.`
      : `Pay your invoice for ${formatRand(signUp.amountNow)} to open your portal. No visit is booked until you do.`,
    `Your next invoice comes on ${next}, and your card pays it on your billing day.`,
  ];
  if (signUp.onceOffTotal) lines.push(`Your once-off clean-up (${formatRand(signUp.onceOffTotal)}) is charged to your card on ${day}.`);
  return lines;
}
