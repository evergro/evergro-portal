// Loads Google Maps once, with the browser key the server keeps in the site config (never in the repo).
// The portal and Desk pass their own way of fetching the key.
let loading: Promise<any> | null = null;

export const KEY_REJECTED_EVENT = "maps-key-rejected";

export function loadGoogleMaps(getKey: () => Promise<string>): Promise<any> {
  const google = (window as any).google;
  if (google?.maps?.geometry && google.maps.places) return Promise.resolve(google.maps);
  loading ??= getKey()
    .then(addScript)
    .catch((failure) => {
      loading = null;
      throw failure;
    });
  return loading;
}

function addScript(key: string): Promise<any> {
  return new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = `https://maps.googleapis.com/maps/api/js?key=${encodeURIComponent(key)}&libraries=geometry,places&v=weekly`;
    script.async = true;
    // Google reports a rejected key (website not allowed, API not enabled) here, not as a script error
    (window as any).gm_authFailure = () => {
      console.error("Google Maps rejected the key. In Google Cloud, allow this website under the key's website restrictions and enable Maps JavaScript API, Places API (New) and Geocoding API.");
      window.dispatchEvent(new CustomEvent(KEY_REJECTED_EVENT));
    };
    script.onload = () => resolve((window as any).google.maps);
    script.onerror = () => reject(new Error("The map could not load."));
    document.head.appendChild(script);
  });
}
