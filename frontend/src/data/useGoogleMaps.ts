import { createResource } from "frappe-ui";
import { config } from "@/config/env";

// Google Maps is loaded once, with the browser key the server holds in the site config. The key is never in the repo.
let loading: Promise<any> | null = null;

export function loadGoogleMaps(): Promise<any> {
  const existing = (window as any).google?.maps?.geometry;
  if (existing) return Promise.resolve((window as any).google.maps);
  loading ??= fetchKey()
    .then(addScript)
    .catch((failure) => {
      loading = null;
      throw failure;
    });
  return loading;
}

async function fetchKey(): Promise<string> {
  const resource = createResource<{ apiKey: string }>({ url: `${config.apiPath}.get_map_config`, method: "GET" });
  const answer = await resource.fetch();
  return answer!.apiKey;
}

function addScript(key: string): Promise<any> {
  return new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = `https://maps.googleapis.com/maps/api/js?key=${encodeURIComponent(key)}&libraries=geometry&v=weekly`;
    script.async = true;
    // Google reports a rejected key (referrer not allowed, API not enabled) here, not as an error in the script
    (window as any).gm_authFailure = () => {
      console.error("Google Maps rejected the key. In Google Cloud, allow this website under the key's website restrictions and enable the Maps JavaScript and Geocoding APIs.");
      window.dispatchEvent(new CustomEvent("maps-key-rejected"));
    };
    script.onload = () => resolve((window as any).google.maps);
    script.onerror = () => reject(new Error("The map could not load."));
    document.head.appendChild(script);
  });
}
