import { flushPromises, mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { computed } from "vue";

const owed = { data: { invoice: null, amountNow: 0, redirect: "", isCancelled: true }, reload: vi.fn() };
const restart = { loading: false, submit: vi.fn().mockResolvedValue({}) };
vi.mock("@/data/useFinishSignUp", () => ({ useFinishSignUp: () => owed, useRestartSignUp: () => restart }));
const logout = vi.fn();
vi.mock("@/config/session", () => ({ logout }));
vi.mock("@/data/useSupport", () => ({
  usePublicSupport: () => computed(() => ({ phone: "082 000 0000", whatsapp: "27820000000" })),
  getPhoneLink: (phone: string) => `tel:${phone}`,
  getWhatsappLink: (number: string) => `https://wa.me/${number}`,
}));
vi.mock("vue-router", () => ({ useRouter: () => ({ push: vi.fn() }) }));

const show = async () => {
  const view = await import("./FinishSignUpView.vue");
  const stubs = { AsyncState: { template: "<div><slot /></div>" }, ThumbPage: { template: "<div><slot /></div>" } };
  return mount(view.default, { global: { stubs } });
};

describe("a cancelled sign-up", () => {
  it("says nothing is owed and starts again on the button", async () => {
    const view = await show();
    expect(view.text()).toContain("nothing is owed");
    expect(view.find('[data-testid="finish-pay"]').exists()).toBe(false);
    await view.get('[data-testid="start-again"]').trigger("click");
    await flushPromises();
    expect(restart.submit).toHaveBeenCalled();
    expect(owed.reload).toHaveBeenCalled();
  });
});

describe("a locked customer", () => {
  it("can log out, as the screen has no menu", async () => {
    const view = await show();
    await view.get('[data-testid="finish-logout"]').trigger("click");
    expect(logout).toHaveBeenCalled();
  });
});
