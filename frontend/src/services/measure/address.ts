import type { LatLngLiteral } from "./shapes";

// One part of a Places API (New) address: `longText` is "Watervalspruit Street", `types` says which part it is
export type AddressComponent = { longText?: string | null; shortText?: string | null; types: string[] };
export type AddressParts = { street: string; suburb: string; city: string; postalCode: string };
export type FoundAddress = AddressParts & { location: LatLngLiteral | null };

// Google names a South African suburb differently from place to place, so the first type that is there wins (spec 047 Decision 2)
const SUBURB_TYPES = ["sublocality_level_1", "sublocality", "neighborhood"];
const CITY_TYPES = ["locality", "postal_town", "administrative_area_level_2"];

export function getAddressParts(components: AddressComponent[], fallbackStreet = ""): AddressParts {
  const find = (types: string[]) => {
    for (const type of types) {
      const text = components.find((component) => component.types.includes(type))?.longText?.trim();
      if (text) return text;
    }
    return "";
  };
  const street = [find(["street_number"]), find(["route"])].filter(Boolean).join(" ");
  const postalCode = find(["postal_code"]);
  return {
    street: find(["route"]) ? street : fallbackStreet.trim(),
    suburb: find(SUBURB_TYPES),
    city: find(CITY_TYPES),
    postalCode: /^\d{4}$/.test(postalCode) ? postalCode : "",
  };
}
