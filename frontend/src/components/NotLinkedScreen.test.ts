import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { computed, ref } from "vue";

vi.mock("@/config/session", () => ({ isNotLinkedToCustomer: ref(true), logout: vi.fn() }));
vi.mock("@/data/useSupport", () => ({
  usePublicSupport: () => computed(() => ({ phone: "082 000 0000", whatsapp: "27820000000" })),
  getPhoneLink: (phone: string) => `tel:${phone}`,
  getWhatsappLink: (number: string) => `https://wa.me/${number}`,
}));

import NotLinkedScreen from "./NotLinkedScreen.vue";

describe("a login with no customer", () => {
  it("can phone or WhatsApp us from the screen that says to contact us", () => {
    const links = mount(NotLinkedScreen).findAll("a").map((link) => link.attributes("href"));
    expect(links).toEqual(["tel:082 000 0000", "https://wa.me/27820000000"]);
  });
});
