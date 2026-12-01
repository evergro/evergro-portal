import type { LatLngLiteral } from "./shapes";

export type PlaceSuggestion = { text: string; prediction: any };
export type FoundPlace = { location: LatLngLiteral; viewport: any | null };

// Address search, biased to South Africa. Uses Places API (New); the legacy Autocomplete widget is closed to new keys.
// When Places is not enabled on the key, suggestions are empty and findPlace geocodes the typed text instead.
// Google Cloud needs Maps JavaScript API, Places API (New) and Geocoding API enabled on the key.
export class PlaceSearch {
  private session: any = null;
  private isPlacesAvailable = true;

  constructor(private maps: any) {}

  async getSuggestions(input: string): Promise<PlaceSuggestion[]> {
    const places = this.maps.places;
    if (!this.isPlacesAvailable || !places?.AutocompleteSuggestion || input.trim().length < 3) return [];
    this.session ??= new places.AutocompleteSessionToken();
    try {
      const { suggestions } = await places.AutocompleteSuggestion.fetchAutocompleteSuggestions({ input, includedRegionCodes: ["za"], sessionToken: this.session });
      return suggestions.filter((item: any) => item.placePrediction).map((item: any) => ({ text: item.placePrediction.text.toString(), prediction: item.placePrediction }));
    } catch (failure) {
      console.error("Places autocomplete is not available: enable Places API (New) on the Google Maps key. Falling back to geocoding.", failure);
      this.isPlacesAvailable = false;
      return [];
    }
  }

  async getPlace(suggestion: PlaceSuggestion): Promise<FoundPlace | null> {
    const place = suggestion.prediction.toPlace();
    await place.fetchFields({ fields: ["location", "viewport"] });
    this.session = null;
    return place.location ? { location: place.location.toJSON(), viewport: place.viewport ?? null } : null;
  }

  // What Enter does without picking a suggestion, and how the map finds a property with no pin.
  // Places Text Search first; the Geocoding API is the fallback when Places is not enabled on the key.
  async findPlace(text: string): Promise<FoundPlace | null> {
    if (!text.trim()) return null;
    return (await this.searchText(text)) ?? (await this.geocode(text));
  }

  private async searchText(text: string): Promise<FoundPlace | null> {
    const Place = this.maps.places?.Place;
    if (!this.isPlacesAvailable || !Place?.searchByText) return null;
    try {
      const { places } = await Place.searchByText({ textQuery: text, fields: ["location", "viewport"], region: "za", maxResultCount: 1 });
      const place = places?.[0];
      return place?.location ? { location: place.location.toJSON(), viewport: place.viewport ?? null } : null;
    } catch (failure) {
      console.error("Places text search is not available: enable Places API (New) on the Google Maps key.", failure);
      return null;
    }
  }

  private async geocode(text: string): Promise<FoundPlace | null> {
    const answer = await new this.maps.Geocoder().geocode({ address: text, region: "za", componentRestrictions: { country: "za" } }).catch((failure: unknown) => {
      console.error("Geocoding is not available: enable Geocoding API on the Google Maps key.", failure);
      return null;
    });
    const result = answer?.results?.[0];
    return result ? { location: result.geometry.location.toJSON(), viewport: result.geometry.viewport ?? null } : null;
  }
}
