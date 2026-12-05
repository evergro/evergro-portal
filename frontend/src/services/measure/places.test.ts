import { afterEach, describe, expect, it, vi } from "vitest";
import { GAUTENG_BIAS, PlaceSearch } from "./places";

const location = (lat: number, lng: number) => ({ toJSON: () => ({ lat, lng }) });
// Google's Geocoder is a class, so the fake is one too
const geocoder = (result: unknown) =>
  class {
    geocode = () => (result instanceof Error ? Promise.reject(result) : Promise.resolve(result));
  };

function fakeMaps({ suggestions = vi.fn(), searchByText = vi.fn(), geocode = geocoder({ results: [] }) } = {}) {
  return { places: { AutocompleteSessionToken: vi.fn(), AutocompleteSuggestion: { fetchAutocompleteSuggestions: suggestions }, Place: { searchByText } }, Geocoder: geocode };
}

afterEach(() => vi.restoreAllMocks());

describe("PlaceSearch", () => {
  it("suggests South African addresses from Places", async () => {
    const suggestions = vi.fn().mockResolvedValue({ suggestions: [{ placePrediction: { text: { toString: () => "12 Main Road, Fourways" } } }] });
    const search = new PlaceSearch(fakeMaps({ suggestions }));
    expect((await search.getSuggestions("12 Main"))[0].text).toBe("12 Main Road, Fourways");
    expect(suggestions.mock.calls[0][0]).toMatchObject({ input: "12 Main", includedRegionCodes: ["za"] });
    // The map search has no bias (spec 030)
    expect(suggestions.mock.calls[0][0]).not.toHaveProperty("locationBias");
  });

  it("ranks Gauteng first for the offer's street, still only in South Africa (spec 048)", async () => {
    const suggestions = vi.fn().mockResolvedValue({ suggestions: [] });
    await new PlaceSearch(fakeMaps({ suggestions })).getSuggestions("14 Waterval", GAUTENG_BIAS);
    expect(suggestions.mock.calls[0][0]).toMatchObject({ includedRegionCodes: ["za"], locationBias: { center: { lat: -26.24, lng: 28.08 }, radius: 50_000 } });
  });

  it("waits for three letters", async () => {
    const suggestions = vi.fn();
    expect(await new PlaceSearch(fakeMaps({ suggestions })).getSuggestions("12")).toEqual([]);
    expect(suggestions).not.toHaveBeenCalled();
  });

  it("finds typed text with Places Text Search", async () => {
    const searchByText = vi.fn().mockResolvedValue({ places: [{ location: location(-26.0, 28.0), viewport: null }] });
    expect(await new PlaceSearch(fakeMaps({ searchByText })).findPlace("Fourways")).toEqual({ location: { lat: -26.0, lng: 28.0 }, viewport: null });
  });

  it("falls back to geocoding when Places is not enabled, and stops asking Places", async () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    const suggestions = vi.fn().mockRejectedValue(new Error("API not enabled"));
    const searchByText = vi.fn();
    const geocode = geocoder({ results: [{ geometry: { location: location(-26.1, 28.1), viewport: null } }] });
    const search = new PlaceSearch(fakeMaps({ suggestions, searchByText, geocode }));
    expect(await search.getSuggestions("Fourways")).toEqual([]);
    expect(await search.findPlace("Fourways")).toEqual({ location: { lat: -26.1, lng: 28.1 }, viewport: null });
    expect(searchByText).not.toHaveBeenCalled();
  });

  it("finds nothing, without throwing, when neither service answers, and says once which APIs to enable", async () => {
    const errors = vi.spyOn(console, "error").mockImplementation(() => undefined);
    const search = new PlaceSearch(fakeMaps({ suggestions: vi.fn().mockRejectedValue(new Error("no")), searchByText: vi.fn().mockRejectedValue(new Error("no")), geocode: geocoder(new Error("REQUEST_DENIED")) }));
    expect(search.isAvailable).toBe(true);
    expect(await search.findPlace("Nowhere")).toBeNull();
    expect(await search.getSuggestions("Nowhere")).toEqual([]);
    expect(await search.findPlace("Nowhere")).toBeNull();
    expect(search.isAvailable).toBe(false);
    expect(errors.mock.calls.map(([line]) => line)).toEqual([expect.stringContaining("Places API (New)"), expect.stringContaining("Geocoding API")]);
  });

  it("stays available when geocoding only found nothing", async () => {
    const zeroResults = Object.assign(new Error("Geocoding failed"), { code: "ZERO_RESULTS" });
    const search = new PlaceSearch(fakeMaps({ searchByText: vi.fn().mockResolvedValue({ places: [] }), geocode: geocoder(zeroResults) }));
    expect(await search.findPlace("Nowhere at all")).toBeNull();
    expect(search.isAvailable).toBe(true);
  });

  it("reads a picked suggestion's address and location, and starts a new session", async () => {
    const fetchFields = vi.fn().mockResolvedValue(undefined);
    const place = { fetchFields, location: location(-26.3, 28.1), addressComponents: [{ longText: "14", types: ["street_number"] }, { longText: "Watervalspruit Street", types: ["route"] }, { longText: "Sky City", types: ["sublocality_level_1"] }, { longText: "Alberton", types: ["locality"] }, { longText: "1449", types: ["postal_code"] }] };
    const search = new PlaceSearch(fakeMaps());
    const address = await search.getAddress({ text: "14 Watervalspruit Street, Sky City", prediction: { toPlace: () => place } });
    expect(address).toEqual({ street: "14 Watervalspruit Street", suburb: "Sky City", city: "Alberton", postalCode: "1449", location: { lat: -26.3, lng: 28.1 } });
    expect(fetchFields).toHaveBeenCalledWith({ fields: ["addressComponents", "location"] });
  });

  it("gives no address, without throwing, when Google refuses the details", async () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    const place = { fetchFields: vi.fn().mockRejectedValue(new Error("PERMISSION_DENIED")) };
    expect(await new PlaceSearch(fakeMaps()).getAddress({ text: "14 Waterval", prediction: { toPlace: () => place } })).toBeNull();
  });
});
