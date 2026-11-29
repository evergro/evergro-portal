import { flushPromises, mount } from "@vue/test-utils";
import { setConfig } from "frappe-ui";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createMemoryHistory, createRouter } from "vue-router";

const profile = {
  name: "Eve Tester",
  firstName: "Eve",
  customerName: "Eve Gardens",
  email: "eve@example.com",
  phone: "0825550100",
  birthday: "1990-05-04",
  since: "November 2026",
  avatar: "ET",
  image: null,
};

async function mountProfile(updateResult: () => Promise<unknown>) {
  const fetcher = vi.fn((options: { url: string }) =>
    options.url.endsWith("update_profile") ? updateResult() : Promise.resolve(profile),
  );
  setConfig("resourceFetcher", fetcher);
  const { default: ProfileView } = await import("./ProfileView.vue");
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: "/:any(.*)", component: ProfileView }] });
  await router.push("/portal/account/profile");
  const wrapper = mount(ProfileView, { global: { plugins: [router] } });
  await flushPromises();
  return { wrapper, fetcher };
}

describe("ProfileView", () => {
  beforeEach(() => vi.resetModules());

  it("shows a number the server refuses under the phone field", async () => {
    const refused = { exc_type: "InvalidPhone", messages: ["This number is on another account. Contact us and we will sort it out."] };
    const { wrapper } = await mountProfile(() => Promise.reject(refused));
    await wrapper.find('input[type="tel"]').setValue("0825550166");
    await wrapper.find("form").trigger("submit");
    await flushPromises();
    expect(wrapper.find("#phone-error").text()).toBe(refused.messages[0]);
    expect(wrapper.find("#birthday-error").text()).toBe("");
  });

  it("shows a birthday the server refuses under the birthday field", async () => {
    const refused = { exc_type: "InvalidBirthday", messages: ["Enter a real date."] };
    const { wrapper } = await mountProfile(() => Promise.reject(refused));
    // The birthday is frappe-ui's DatePicker; picking a day emits the ISO date
    wrapper.findComponent({ name: "DatePicker" }).vm.$emit("update:modelValue", "1991-01-01");
    await wrapper.find("form").trigger("submit");
    await flushPromises();
    expect(wrapper.find("#birthday-error").text()).toBe("Enter a real date.");
    expect(wrapper.find("#phone-error").text()).toBe("");
  });

  it("keeps what the customer is typing when the profile reloads, say after a photo upload", async () => {
    const { wrapper } = await mountProfile(() => Promise.resolve({ status: "ok" }));
    await wrapper.find('input[type="tel"]').setValue("082 555 0199");
    const { useProfile } = await import("@/data/useProfile");
    await useProfile().reload();
    await flushPromises();
    expect((wrapper.find('input[type="tel"]').element as HTMLInputElement).value).toBe("082 555 0199");
    expect(wrapper.find("#birthday").text()).toBe("4 May 1990");
  });

  it("sends only the phone and the birthday", async () => {
    const { wrapper, fetcher } = await mountProfile(() => Promise.resolve({ status: "ok" }));
    await wrapper.find('input[type="tel"]').setValue("082 555 0101");
    await wrapper.find("form").trigger("submit");
    await flushPromises();
    const update = fetcher.mock.calls.find(([options]) => options.url.endsWith("update_profile"))![0];
    expect(update).toMatchObject({ method: "POST", params: { phone: "082 555 0101", birthday: "1990-05-04" } });
  });
});
