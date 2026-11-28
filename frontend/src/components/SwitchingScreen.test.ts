import { mount } from "@vue/test-utils";
import { setConfig } from "frappe-ui";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const profile = {
  name: "Ntando Mazibuko",
  firstName: "Ntando",
  customerName: "Evergro Landscapers",
  email: "n@example.com",
  phone: "",
  birthday: "",
  since: "March 2022",
  avatar: "NM",
  image: null,
};
const accounts = [{ id: "Evergro Landscapers", name: "Evergro Landscapers", isActive: true }];

describe("SwitchingScreen", () => {
  beforeEach(() => {
    vi.resetModules();
    vi.useFakeTimers();
    sessionStorage.clear();
  });
  afterEach(() => vi.useRealTimers());

  it("names the customer, stays while data loads and goes once the new customer's data is in", async () => {
    sessionStorage.setItem("portal.switchingTo", "Evergro Landscapers");
    let resolveProfile: (value: unknown) => void = () => {};
    setConfig(
      "resourceFetcher",
      vi.fn(({ url }: { url: string }) =>
        url.endsWith("get_profile") ? new Promise((resolve) => (resolveProfile = resolve)) : Promise.resolve(accounts),
      ),
    );
    const { default: SwitchingScreen } = await import("./SwitchingScreen.vue");

    const wrapper = mount(SwitchingScreen);
    expect(wrapper.text()).toContain("Evergro Landscapers");

    await vi.advanceTimersByTimeAsync(2000);
    expect(wrapper.text()).toContain("Evergro Landscapers");

    resolveProfile(profile);
    await vi.advanceTimersByTimeAsync(1000);
    expect(wrapper.text()).toBe("");
    expect(sessionStorage.getItem("portal.switchingTo")).toBeNull();
  });

  it("shows nothing when no switch is under way", async () => {
    setConfig("resourceFetcher", vi.fn().mockResolvedValue(accounts));
    const { default: SwitchingScreen } = await import("./SwitchingScreen.vue");
    expect(mount(SwitchingScreen).text()).toBe("");
  });
});
