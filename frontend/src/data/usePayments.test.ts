import { setConfig } from "frappe-ui";
import { describe, expect, it, vi } from "vitest";
import type { PaymentCard } from "@/types";
import { usePaymentMethod } from "./usePayments";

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
