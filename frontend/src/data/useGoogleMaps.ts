import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import { loadGoogleMaps as loadWithKey } from "@/services/measure/loader";

// Google Maps with the browser key the server holds in the site config. The key is never in the repo.
export function loadGoogleMaps(): Promise<any> {
  return loadWithKey(fetchKey);
}

async function fetchKey(): Promise<string> {
  const resource = createResource<{ apiKey: string }>({ url: `${config.apiPath}.get_map_config`, method: "GET" });
  const answer = await resource.fetch();
  return answer!.apiKey;
}
