import { setConfig } from "frappe-ui";
import { describe, expect, it, vi } from "vitest";
import type { PaymentCard, Transaction } from "@/types";
import { getInvoiceDownloadUrl, usePaymentMethod, useStartCardUpdate, useTransactions } from "./usePayments";

const card: PaymentCard = { type: "Visa", last4: "4242", expiry: "08/30", cardholder: "" };

describe("usePaymentMethod", () => {
  it("reads the card from get_payment_method with GET", async () => {
    const fetcher = vi.fn().mockResolvedValue(card);
    setConfig("resourceFetcher", fetcher);

    const resource = usePaymentMethod();
    await vi.waitFor(() => expect(resource.data).toEqual(card));

    expect(fetcher.mock.calls[0][0]).toMatchObject({ url: "portal.api.portal.get_payment_method", method: "GET" });
  });
});

describe("useTransactions", () => {
  it("reads the history from get_transactions with GET", async () => {
    const rows: Transaction[] = [{ id: "ACC-SINV-1", date: "1 June 2026", amount: 800, status: "Due", type: "Invoice" }];
    const fetcher = vi.fn().mockResolvedValue(rows);
    setConfig("resourceFetcher", fetcher);

    const resource = useTransactions();
    await vi.waitFor(() => expect(resource.data).toEqual(rows));

    expect(fetcher.mock.calls[0][0]).toMatchObject({ url: "portal.api.portal.get_transactions", method: "GET" });
  });
});

describe("getInvoiceDownloadUrl", () => {
  it("points at download_invoice with the invoice encoded", () => {
    expect(getInvoiceDownloadUrl("ACC-SINV-2026/1")).toBe(
      "/api/method/portal.api.portal.download_invoice?invoice=ACC-SINV-2026%2F1",
    );
  });
});

describe("useStartCardUpdate", () => {
  it("starts the card check with POST", async () => {
    const fetcher = vi.fn().mockResolvedValue({ url: "/paystack-checkout/LOG", amount: 1 });
    setConfig("resourceFetcher", fetcher);

    const resource = useStartCardUpdate();
    await resource.submit();

    expect(fetcher.mock.calls[0][0]).toMatchObject({ url: "portal.api.portal.start_card_update", method: "POST" });
    expect(resource.data).toEqual({ url: "/paystack-checkout/LOG", amount: 1 });
  });
});
