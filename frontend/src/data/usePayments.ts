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
