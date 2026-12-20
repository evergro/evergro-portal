import type { QuoteAcceptance, QuoteChoice, SharedQuote, SharedQuoteLine } from "@/types";

export type Payment = "deposit" | "prepay";

// A required line is always chosen; an optional one only when added
export const getChosenLines = (quote: Pick<SharedQuote, "lines">, added: string[]): SharedQuoteLine[] =>
  quote.lines.filter((line) => !line.isOptional || added.includes(line.id));

// The plan the page opens on: the one staff flagged, else the first. Null when the quote has no options (spec 061)
export const getRecommendedChoice = (choices: QuoteChoice[]): string | null => (choices.find((choice) => choice.isRecommended) ?? choices[0])?.id ?? null;

export const getChoiceId = (choices: QuoteChoice[], packageId: string, frequency: string): string | null =>
  choices.find((choice) => choice.packageId === packageId && choice.frequency === frequency)?.id ?? null;

// The quote as one plan reads it: the lines every plan shares and the lines of the picked option, with its own total
export function getQuoteForChoice<T extends Pick<SharedQuote, "lines" | "total" | "choices">>(quote: T, picked: string | null): T {
  if (!quote.choices.length || !picked) return quote;
  const lines = quote.lines.filter((line) => !line.choice || line.choice === picked);
  return { ...quote, lines, total: sum(lines.filter((line) => !line.isOptional)) };
}

const sum = (lines: SharedQuoteLine[]) => Math.round(lines.reduce((total, line) => total + line.amount, 0) * 100) / 100;

export function getTotals(quote: Pick<SharedQuote, "lines">, added: string[]) {
  const chosen = getChosenLines(quote, added);
  const monthly = sum(chosen.filter((line) => line.frequency === "monthly"));
  const once = sum(chosen.filter((line) => line.frequency === "once"));
  return { chosen, monthly, once, total: sum(chosen) };
}

// Once the person has accepted, the quote in hand is old: the page may leave for the checkout and come back with Back.
// Only the extras they added stay, as part of the quote (spec 052)
export function getShownQuote<T extends Pick<SharedQuote, "status" | "lines">>(quote: T, result: QuoteAcceptance | null, added: string[] = []): T {
  if (!result) return quote;
  return { ...quote, status: "accepted", lines: getChosenLines(quote, added).map((line) => ({ ...line, isOptional: false })) };
}

type Terms = Pick<SharedQuote, "kind" | "depositPercent" | "depositThreshold" | "prepayPercent" | "prepayMinimum">;

const part = (total: number, percent: number) => Math.round(total * percent) / 100;

// What can be paid now: nothing for a monthly plan; the whole total at or under the threshold, the deposit above it;
// Pre-pay only above the minimum (the server checks both again)
export function getPayments(quote: Terms, total: number) {
  if (quote.kind === "plan") return { deposit: 0, prepay: 0, saving: 0, hasPrepay: false, isFullPayment: false };
  const hasPrepay = quote.prepayPercent > 0 && total > quote.prepayMinimum;
  const saving = hasPrepay ? part(total, quote.prepayPercent) : 0;
  const isFullPayment = total <= quote.depositThreshold;
  const deposit = isFullPayment ? total : part(total, quote.depositPercent);
  return { deposit, prepay: Math.round((total - saving) * 100) / 100, saving, hasPrepay, isFullPayment };
}

// The one line under Pre-pay; none when an unpaid order keeps its discount
export const getPrepayWarning = (days: number): string =>
  days > 0 ? `The discount falls away if unpaid after ${days} ${days === 1 ? "day" : "days"}.` : "";
