import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import { getActiveCard, getTransactions } from "@/services/api";
import type { PaymentCard, Transaction } from "@/types";

// The customer's one card, or null when they have none. No `cache`: a login can switch customers
export function usePaymentMethod() {
  return createResource<PaymentCard | null>({
    url: `${config.apiPath}.get_payment_method`,
    method: "GET",
    auto: true,
    ...(config.useMockApi ? { resourceFetcher: getActiveCard } : {}),
  });
}

// Invoices and payments, newest first
export function useTransactions() {
  return createResource<Transaction[]>({
    url: `${config.apiPath}.get_transactions`,
    method: "GET",
    auto: true,
    ...(config.useMockApi ? { resourceFetcher: getTransactions } : {}),
  });
}

// A plain link, so the browser downloads the PDF with the session cookie
export const getInvoiceDownloadUrl = (invoice: string) =>
  `/api/method/${config.apiPath}.download_invoice?invoice=${encodeURIComponent(invoice)}`;

// The checkout page for an invoice: { url } of the frappe_paystack page, and the invoice it pays, which is the newest
// version when the one asked for was cancelled and amended. An open one is reused
export function useStartInvoicePayment() {
  return createResource<{ url: string; invoice: string }>({
    url: `${config.apiPath}.start_invoice_payment`,
    method: "POST",
    ...(config.useMockApi ? { resourceFetcher: async (params: { invoice: string }) => ({ url: "/paystack-checkout/MOCK", invoice: params.invoice }) } : {}),
  });
}

// The oldest unpaid invoice, which "Pay current invoice" opens
export const getOldestUnpaidInvoice = (transactions: Transaction[]) =>
  transactions.filter((row) => row.type === "Invoice" && row.status !== "Paid").at(-1)?.id;

// The card check that proves and saves a new card: { url } of the frappe_paystack page and the amount it charges
export function useStartCardUpdate() {
  return createResource<{ url: string; amount: number }>({
    url: `${config.apiPath}.start_card_update`,
    method: "POST",
    ...(config.useMockApi ? { resourceFetcher: async () => ({ url: "/paystack-checkout/MOCK", amount: 1 }) } : {}),
  });
}
