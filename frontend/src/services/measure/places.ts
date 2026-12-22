import { getAddressParts, type FoundAddress } from "./address";
import { dropExpiredPlaces, readPlace, writePlace } from "./placeCache";
import type { LatLngLiteral } from "./shapes";

export type PlaceSuggestion = { text: string; prediction: any };
export type FoundPlace = { location: LatLngLiteral; viewport: any | null };
// A circle Google ranks suggestions near first, without leaving out places outside it
export type LocationBias = { center: LatLngLiteral; radius: number };

// The offer's street field (spec 048 Decision 13): round Johannesburg and Alberton, 50 km (Google's largest bias circle)
export const GAUTENG_BIAS: LocationBias = { center: { lat: -26.24, lng: 28.08 }, radius: 50_000 };

// How long a map waits for the property's address before it opens on the default centre
export const START_WAIT = 6_000;

// What every search box says when Google refuses both Places and Geocoding (spec 030 Decision 5)
export const SEARCH_UNAVAILABLE = "Search is not available right now";

// Address search, biased to South Africa. Uses Places API (New); the legacy Autocomplete widget is closed to new keys.
// When Places is not enabled on the key, suggestions are empty and findPlace geocodes the typed text instead.
// Google Cloud needs Maps JavaScript API, Places API (New) and Geocoding API enabled on the key.
// A refusal is written to the console once per service, naming the API to enable; the map itself keeps working.
// A plain object, so a place reads the same from Google and from the browser's memory; fitBounds takes either
const toFoundPlace = (location: any, viewport: any): FoundPlace => ({ location: location.toJSON(), viewport: viewport?.toJSON?.() ?? viewport ?? null });

// The remembered answer, else Google's. Nothing found is not remembered: it may be found tomorrow.
async function remember<Found>(key: string | undefined, lookUp: () => Promise<Found | null>): Promise<Found | null> {
  const kept = key ? readPlace<Found>(key) : null;
  if (kept) return kept;
  const found = await lookUp();
  if (key && found) writePlace(key, found);
  return found;
}

export class PlaceSearch {
  private session: any = null;
  private isPlacesAvailable = true;
  private isGeocodingAvailable = true;

  constructor(private maps: any) {
    dropExpiredPlaces();
  }

  // False once Google has refused both services: no search can work until the key is fixed
  get isAvailable(): boolean {
    return this.isPlacesAvailable || this.isGeocodingAvailable;
  }

  // `bias` ranks nearby places first; the results stay limited to South Africa. The map search passes none (spec 030)
  async getSuggestions(input: string, bias?: LocationBias): Promise<PlaceSuggestion[]> {
    const places = this.maps.places;
    if (!this.isPlacesAvailable || !places?.AutocompleteSuggestion || input.trim().length < 3) return [];
    this.session ??= new places.AutocompleteSessionToken();
    try {
      const { suggestions } = await places.AutocompleteSuggestion.fetchAutocompleteSuggestions({ input, includedRegionCodes: ["za"], sessionToken: this.session, ...(bias ? { locationBias: bias } : {}) });
      return suggestions.filter((item: any) => item.placePrediction).map((item: any) => ({ text: item.placePrediction.text.toString(), prediction: item.placePrediction }));
    } catch {
      this.refusePlaces();
      return [];
    }
  }

  async getPlace(suggestion: PlaceSuggestion): Promise<FoundPlace | null> {
    const id = suggestion.prediction.placeId;
    const found = await remember(id && `place:${id}`, async () => {
      const place = suggestion.prediction.toPlace();
      await place.fetchFields({ fields: ["location", "viewport"] });
      return place.location ? toFoundPlace(place.location, place.viewport) : null;
    });
    this.session = null;
    return found;
  }

  // The address parts of a picked suggestion, for the offer's address step (spec 047). Null when Google refuses the details.
  async getAddress(suggestion: PlaceSuggestion): Promise<FoundAddress | null> {
    const prediction = suggestion.prediction;
    try {
      const found = await remember(prediction.placeId && `address:${prediction.placeId}`, async () => {
        const place = prediction.toPlace();
        await place.fetchFields({ fields: ["addressComponents", "location"] });
        const firstLine = prediction.mainText?.toString() ?? suggestion.text.split(",")[0];
        return { ...getAddressParts(place.addressComponents ?? [], firstLine), location: place.location?.toJSON() ?? null };
      });
      this.session = null;
      return found;
    } catch {
      this.refusePlaces();
      return null;
    }
  }

  // What Enter does without picking a suggestion, and how the map finds a property with no pin.
  // Places Text Search first; the Geocoding API is the fallback when Places is not enabled on the key.
  async findPlace(text: string): Promise<FoundPlace | null> {
    const words = text.trim().replace(/\s+/g, " ").toLowerCase();
    if (!words) return null;
    return remember(`find:${words}`, async () => (await this.searchText(text)) ?? (await this.geocode(text)));
  }

  // Where a map opens for a property with no pin. A slow answer must not keep the map away: the box still searches.
  async findStart(text: string): Promise<FoundPlace | null> {
    let timer: ReturnType<typeof setTimeout>;
    const tooSlow = new Promise<null>((resolve) => (timer = setTimeout(() => resolve(null), START_WAIT)));
    return Promise.race([this.findPlace(text), tooSlow]).finally(() => clearTimeout(timer));
  }

  private async searchText(text: string): Promise<FoundPlace | null> {
    const Place = this.maps.places?.Place;
    if (!this.isPlacesAvailable || !Place?.searchByText) return null;
    try {
      const { places } = await Place.searchByText({ textQuery: text, fields: ["location", "viewport"], region: "za", maxResultCount: 1 });
      const place = places?.[0];
      return place?.location ? toFoundPlace(place.location, place.viewport) : null;
    } catch {
      this.refusePlaces();
      return null;
    }
  }

  private async geocode(text: string): Promise<FoundPlace | null> {
    if (!this.isGeocodingAvailable) return null;
    const answer = await new this.maps.Geocoder().geocode({ address: text, region: "za", componentRestrictions: { country: "za" } }).catch((failure: any) => {
      // Google rejects "nothing found" too; only a real refusal turns geocoding off
      if (!String(failure?.code ?? failure?.message).includes("ZERO_RESULTS")) this.refuseGeocoding();
      return null;
    });
    const result = answer?.results?.[0];
    return result ? toFoundPlace(result.geometry.location, result.geometry.viewport) : null;
  }

  private refusePlaces() {
    if (!this.isPlacesAvailable) return;
    this.isPlacesAvailable = false;
    console.error("Google refused Places: enable Places API (New) on the Google Maps key in Google Cloud. Search falls back to the Geocoding API.");
  }

  private refuseGeocoding() {
    this.isGeocodingAvailable = false;
    console.error("Google refused geocoding: enable Geocoding API on the Google Maps key in Google Cloud.");
  }
}
