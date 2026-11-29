import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import { getActiveCard } from "@/services/api";
import type { PaymentCard } from "@/types";

// The customer's one card, or null when they have none. No `cache`: a login can switch customers
export function usePaymentMethod() {
  return createResource<PaymentCard | null>({
    url: `${config.apiPath}.get_payment_method`,
    method: "GET",
    auto: true,
    ...(config.useMockApi ? { resourceFetcher: getActiveCard } : {}),
  });
}
