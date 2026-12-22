import { formatMoney } from "@/data/useQuote";
import type { HomeData, PaymentAlert } from "@/types";

// Home shows one of these at a time, the first that applies (spec 073)
export type HomeAlert = "payment" | "hold" | "notice" | "quote" | "card" | "birthday";

export function getHomeAlert(home: HomeData | null | undefined, isCardSnoozed: boolean): HomeAlert | null {
  if (!home) return null;
  const candidates: [HomeAlert, unknown][] = [
    ["payment", home.paymentAlert],
    ["hold", home.isOnHold],
    ["notice", home.notice],
    ["quote", home.openQuote],
    ["card", home.cardPrompt && !isCardSnoozed],
    ["birthday", home.birthdayMonth],
  ];
  return candidates.find(([, value]) => value)?.[0] ?? null;
}

export function getPaymentWords(alert: PaymentAlert, isOnHold: boolean) {
  const isSingle = alert.count === 1;
  const amount = formatMoney(alert.amount);
  const isDeclined = alert.reason === "declined";
  let title = isSingle ? "Your invoice is overdue" : `You have ${alert.count} overdue invoices`;
  let body = isSingle ? `Invoice ${alert.invoice} (${amount}) is overdue.` : `Together they come to ${amount}.`;
  if (isDeclined) {
    title = "Your payment did not go through";
    const failure = alert.isCardDeclined ? "Your card was declined" : "The payment did not go through";
    body = isSingle ? `${failure} for invoice ${alert.invoice} (${amount}).` : `${alert.count} invoices still need paying, ${amount} in total.`;
  }
  if (alert.isByTransfer) body += " Please pay by EFT and use the invoice number as your reference.";
  if (isOnHold) body += " Your visits are on hold until it is paid.";
  // Several invoices, or an EFT payer: the list, where the invoices are
  const isList = !isSingle || alert.isByTransfer;
  const action = isList ? (isSingle ? "View invoice" : "View invoices") : isDeclined ? "Fix payment" : "Pay now";
  const to = isList
    ? { path: "/portal/account/payments/transactions" }
    : { path: "/portal/account/payments/checkout", query: { invoice: alert.invoice! } };
  return { title, body, action, to };
}
