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

// The server checks the customer is one of theirs. A loading screen covers the page reload, so no data from the other customer stays on screen.
export async function switchCustomer(customer: string, customerName: string) {
  startSwitching(customerName);
  await call(`${config.apiPath}.switch_customer`, { customer });
  window.location.reload();
}
