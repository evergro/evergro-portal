import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import { getProperties } from "@/services/api";
import type { Property } from "@/types";

// A new resource each time the list opens, so a plan staff just added shows.
// No `cache` option: the browser cache is not keyed by customer, and a login can switch customers
export function useProperties() {
  return createResource<Property[]>({
    url: `${config.apiPath}.get_properties`,
    method: "GET",
    auto: true,
    // One flag, VITE_USE_MOCK_API, switches the whole app to the mocks
    ...(config.useMockApi ? { resourceFetcher: getProperties } : {}),
  });
}
