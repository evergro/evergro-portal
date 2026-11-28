import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import { getCustomer } from "@/services/api";
import type { Customer } from "@/types";

let profile: ReturnType<typeof createResource<Customer>> | undefined;

// One shared resource, so the header and the Account screen are served by one request
export function useProfile() {
  profile ??= createResource<Customer>({
    url: `${config.apiPath}.get_profile`,
    method: "GET",
    cache: ["portal", "profile"],
    auto: true,
    // One flag, VITE_USE_MOCK_API, switches the whole app to the mocks
    ...(config.useMockApi ? { resourceFetcher: getCustomer } : {}),
  });
  return profile;
}
