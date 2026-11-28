import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import type { Customer } from "@/types";

export function useProfile() {
  return createResource<Customer>({
    url: `${config.apiPath}.get_profile`,
    method: "GET",
    cache: ["portal", "profile"],
    auto: true,
  });
}
