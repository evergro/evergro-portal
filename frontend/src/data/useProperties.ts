import { toValue, type MaybeRefOrGetter } from "vue";
import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import { getProperties, getProperty } from "@/services/api";
import { getTotals } from "@/services/measure/shapes";
import type { MeasureShape, Property } from "@/types";

// A new resource each time the list opens, so a plan staff just added shows.
// No `cache` option: the browser cache is not keyed by customer, and a login can switch customers
export function useProperties() {
  return createResource<Property[]>({
    url: `${config.apiPath}.get_properties`,
    method: "GET",
    auto: true,
    // One flag, VITE_USE_MOCK_API, switches the whole app to the mocks
    ...(config.useMockApi ? { resourceFetcher: getProperties } : {}),
  });
}

// One property. Someone else's property and a missing one both come back as DoesNotExistError
export function useProperty(propertyId: MaybeRefOrGetter<string>) {
  return createResource<Property>({
    url: `${config.apiPath}.get_property`,
    method: "GET",
    makeParams: () => ({ property_id: toValue(propertyId) }),
    auto: true,
    ...(config.useMockApi ? { resourceFetcher: () => getProperty(toValue(propertyId)) } : {}),
  });
}

export function useUpdateAccessNotes() {
  return createResource<Property>({
    url: `${config.apiPath}.update_access_notes`,
    method: "POST",
    ...(config.useMockApi
      ? { resourceFetcher: async (params: { property_id: string; notes: string }) => ({ ...(await getProperty(params.property_id))!, accessNotes: params.notes || null }) }
      : {}),
  });
}

export function useSetPropertyLocation() {
  return createResource<Property>({
    url: `${config.apiPath}.set_property_location`,
    method: "POST",
    ...(config.useMockApi
      ? {
          resourceFetcher: async (params: { property_id: string; latitude: number; longitude: number; shapes: MeasureShape[] }) => {
            const totals = getTotals(params.shapes);
            return { ...(await getProperty(params.property_id))!, latitude: params.latitude, longitude: params.longitude, lawnShapes: params.shapes, lawnArea: totals.grass || null, pavingArea: totals.paving || null, bedsArea: totals.beds || null };
          },
        }
      : {}),
  });
}

// Start this plan (spec 028): the server prices it again and refuses without a card (NoSavedCard)
export function useStartPropertyPlan() {
  return createResource<Property>({
    url: `${config.apiPath}.start_property_plan`,
    method: "POST",
  });
}
