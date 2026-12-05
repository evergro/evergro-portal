import { describe, expect, it } from "vitest";
import { getAddressParts, type AddressComponent } from "./address";

const part = (longText: string, ...types: string[]): AddressComponent => ({ longText, shortText: longText, types });
const base = [part("14", "street_number"), part("Watervalspruit Street", "route"), part("Alberton", "locality", "political"), part("1449", "postal_code")];

describe("getAddressParts", () => {
  it("reads street, suburb, city and postal code", () => {
    expect(getAddressParts([...base, part("Sky City", "sublocality_level_1", "sublocality", "political")])).toEqual({ street: "14 Watervalspruit Street", suburb: "Sky City", city: "Alberton", postalCode: "1449" });
  });

  it.each([
    ["sublocality_level_1", [part("Sky City", "sublocality_level_1"), part("Other", "neighborhood")]],
    ["sublocality", [part("Sky City", "sublocality"), part("Other", "neighborhood")]],
    ["neighborhood", [part("Sky City", "neighborhood")]],
  ])("takes the suburb from %s", (_type, suburbs) => {
    expect(getAddressParts([...base, ...suburbs]).suburb).toBe("Sky City");
  });

  it("prefers sublocality_level_1 to a neighborhood listed first", () => {
    expect(getAddressParts([part("Other", "neighborhood"), part("Sky City", "sublocality_level_1"), ...base]).suburb).toBe("Sky City");
  });

  it("takes the city from locality, then the municipality", () => {
    expect(getAddressParts([part("Ekurhuleni", "administrative_area_level_2"), ...base]).city).toBe("Alberton");
    expect(getAddressParts([part("Ekurhuleni", "administrative_area_level_2")]).city).toBe("Ekurhuleni");
  });

  it("keeps only a 4 digit postal code", () => {
    expect(getAddressParts([part("14490", "postal_code")]).postalCode).toBe("");
    expect(getAddressParts([part("0181", "postal_code")]).postalCode).toBe("0181");
  });

  it("leaves missing parts empty and uses the suggestion's first line when there is no route", () => {
    expect(getAddressParts([], "Sky City Mall ")).toEqual({ street: "Sky City Mall", suburb: "", city: "", postalCode: "" });
  });

  it("gives a street without a number when Google has none", () => {
    expect(getAddressParts([part("Watervalspruit Street", "route")]).street).toBe("Watervalspruit Street");
  });
});
