import { setConfig } from "frappe-ui";
import { describe, expect, it, vi } from "vitest";
import type { Property } from "@/types";
import { useProperties, useProperty } from "./useProperties";

const property: Property = {
  id: "ADDR-1",
  address: "24 Jacaranda Lane, Johannesburg",
  photo: null,
  lastVisit: null,
  plans: [],
  accessNotes: null,
  latitude: null,
  longitude: null,
  lawnArea: null,
  areaBand: null,
  pavingArea: null,
  bedsArea: null,
    lawnShapes: [],
    isLawnVerified: false,
    isBandPricing: false,
    offer: null,
};

describe("useProperties", () => {
  it("reads the list from get_properties with GET", async () => {
    const fetcher = vi.fn().mockResolvedValue([property]);
    setConfig("resourceFetcher", fetcher);

    const resource = useProperties();
    await vi.waitFor(() => expect(resource.data).toEqual([property]));

    expect(fetcher).toHaveBeenCalledOnce();
    expect(fetcher.mock.calls[0][0]).toMatchObject({ url: "portal.api.portal.get_properties", method: "GET" });
  });

  it("reads one property from get_property with its id", async () => {
    const fetcher = vi.fn().mockResolvedValue(property);
    setConfig("resourceFetcher", fetcher);

    const resource = useProperty(() => "ADDR-1");
    await vi.waitFor(() => expect(resource.data).toEqual(property));

    expect(fetcher.mock.calls[0][0]).toMatchObject({
      url: "portal.api.portal.get_property",
      method: "GET",
      params: { property_id: "ADDR-1" },
    });
  });
});
