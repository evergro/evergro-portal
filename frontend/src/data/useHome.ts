import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import { getHome } from "@/services/api";
import type { HomeData } from "@/types";

// A new resource each time Home opens, so it shows fresh visits.
// No `cache` option: the browser cache is not keyed by customer, and a login can switch customers
// Closing the guide is remembered on the server for this person (spec 025 Decision 15)
export const useDismissHomeGuide = () => createResource({ url: `${config.apiPath}.dismiss_home_guide`, method: "POST" });

export function useHome() {
  return createResource<HomeData>({
    url: `${config.apiPath}.get_home`,
    method: "GET",
    auto: true,
    // One flag, VITE_USE_MOCK_API, switches the whole app to the mocks
    ...(config.useMockApi ? { resourceFetcher: getHome } : {}),
  });
}
