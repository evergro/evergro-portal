import { createResource } from "frappe-ui";
import { config } from "@/config/env";

export interface FinishSignUp {
  invoice: string | null;
  amountNow: number;
  redirect: string;
}

// What the customer owes now and the page that takes it (spec 064)
export function useFinishSignUp() {
  return createResource<FinishSignUp>({
    url: `${config.apiPath}.get_finish_sign_up`,
    method: "GET",
    auto: true,
    ...(config.useMockApi ? { resourceFetcher: async () => ({ invoice: null, amountNow: 1, redirect: "/portal/account/payments/card?first=1" }) } : {}),
  });
}
