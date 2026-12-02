import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import type { Property } from "@/types";
import LawnMap from "./LawnMap.vue";

const property: Property = {
  id: "ADDR-1",
  address: "24 Jacaranda Lane, Johannesburg",
  photo: null,
  lastVisit: null,
  plans: [],
  accessNotes: null,
  latitude: -26.1,
  longitude: 28.0,
  lawnArea: 296,
  areaBand: "200 to 300 m²",
  pavingArea: 120,
  bedsArea: null,
  lawnShapes: [],
  isLawnVerified: false,
  isBandPricing: true,
  offer: null,
};

const mountCard = (values: Partial<Property>) => mount(LawnMap, { props: { property: { ...property, ...values } }, global: { stubs: { RouterLink: true } } });

describe("LawnMap", () => {
  it("shows the size band when lawns are priced by band", () => {
    expect(mountCard({}).find('[data-testid="lawn-band"]').text()).toBe("200 to 300 m²");
  });

  it("hides the size band when lawns are priced per m²", () => {
    const card = mountCard({ isBandPricing: false });
    expect(card.find('[data-testid="lawn-band"]').exists()).toBe(false);
    expect(card.find('[data-testid="lawn-area"]').text()).toBe("296 m²");
  });
});
