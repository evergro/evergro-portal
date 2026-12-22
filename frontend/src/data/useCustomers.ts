import { computed } from "vue";
import { call, createResource } from "frappe-ui";
import { config } from "@/config/env";
import { getCustomerAccounts } from "@/services/api";
import { startSwitching } from "./useSwitching";
import type { CustomerAccount } from "@/types";

let customers: ReturnType<typeof createResource<CustomerAccount[]>> | undefined;

// The customers this login can use, with the active one marked. Not cached in the browser, because the cache is not keyed by customer.
export function useCustomers() {
  customers ??= createResource<CustomerAccount[]>({
    url: `${config.apiPath}.get_customers`,
    method: "GET",
    auto: true,
    ...(config.useMockApi ? { resourceFetcher: getCustomerAccounts } : {}),
  });
  return customers;
}

// True for a commercial customer who pays by EFT: the payment screens then say nothing of cards
export function useIsByTransfer() {
  const resource = useCustomers();
  return computed(() => Boolean(resource.data?.find((account) => account.isActive)?.isByTransfer));
}

// The server checks the customer is one of theirs. A loading screen covers the page reload, so no data from the other customer stays on screen.
export async function switchCustomer(customer: string, customerName: string) {
  startSwitching(customerName);
  await call(`${config.apiPath}.switch_customer`, { customer });
  window.location.reload();
}

// Pages an unpaid sign-up may open: the Finish screen and the two payment pages it leads to (spec 064). The server refuses everything else.
const PAYING_PATHS = ["/portal/finish-sign-up", "/portal/account/payments/card", "/portal/account/payments/checkout"];

export const FINISH_SIGN_UP_PATH = "/portal/finish-sign-up";

export function isLockedOut(accounts: CustomerAccount[] | null | undefined, path: string): boolean {
  const active = accounts?.find((account) => account.isActive);
  return Boolean(active?.isSignUpUnpaid) && path.startsWith("/portal") && !PAYING_PATHS.includes(path);
}

// Asked on every move while the sign-up is unpaid, so paying opens the portal at once
export async function shouldFinishSignUp(path: string): Promise<boolean> {
  if (!path.startsWith("/portal")) return false;
  const resource = useCustomers();
  try {
    if (!resource.data) await (resource.promise ?? resource.reload());
    else if (resource.data.some((account) => account.isActive && account.isSignUpUnpaid)) await resource.reload();
  } catch {
    return false;
  }
  return isLockedOut(resource.data, path);
}
