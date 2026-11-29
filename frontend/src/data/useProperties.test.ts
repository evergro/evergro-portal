import { setConfig } from "frappe-ui";
import { describe, expect, it, vi } from "vitest";
import type { Property } from "@/types";
import { useProperties } from "./useProperties";

const property: Property = {
  id: "ADDR-1",
  address: "24 Jacaranda Lane, Johannesburg",
  photo: null,
  lastVisit: null,
  plans: [],
  accessNotes: null,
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
});
