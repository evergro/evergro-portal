import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import { getCustomer } from "@/services/api";
import type { Customer } from "@/types";

let profile: ReturnType<typeof createResource<Customer>> | undefined;

// One shared resource, so the header and the Account screen are served by one request.
// No `cache` option: the browser cache is not keyed by customer, and a login can switch customers
export function useProfile() {
  profile ??= createResource<Customer>({
    url: `${config.apiPath}.get_profile`,
    method: "GET",
    auto: true,
    // One flag, VITE_USE_MOCK_API, switches the whole app to the mocks
    ...(config.useMockApi ? { resourceFetcher: getCustomer } : {}),
  });
  return profile;
}

export function useUpdatePassword() {
  return createResource<{ status: string }>({
    url: `${config.apiPath}.update_password`,
    method: "POST",
    ...(config.useMockApi ? { resourceFetcher: async () => ({ status: "ok" }) } : {}),
  });
}

export function useUpdateProfile() {
  return createResource<{ status: string }>({
    url: `${config.apiPath}.update_profile`,
    method: "POST",
    ...(config.useMockApi ? { resourceFetcher: async () => ({ status: "ok" }) } : {}),
  });
}
