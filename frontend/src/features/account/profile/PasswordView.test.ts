import { flushPromises, mount } from "@vue/test-utils";
import { setConfig } from "frappe-ui";
import { beforeEach, describe, expect, it, vi } from "vitest";

async function mountPassword(result: () => Promise<unknown>) {
  const fetcher = vi.fn((_options: { url: string; method: string; params: unknown }) => result());
  setConfig("resourceFetcher", fetcher);
  const { default: PasswordView } = await import("./PasswordView.vue");
  const wrapper = mount(PasswordView);
  return { wrapper, fetcher };
}

async function fill(wrapper: Awaited<ReturnType<typeof mountPassword>>["wrapper"], current: string, password: string, confirm = password) {
  const inputs = wrapper.findAll('input[type="password"]');
  await inputs[0].setValue(current);
  await inputs[1].setValue(password);
  await inputs[2].setValue(confirm);
  await wrapper.find("form").trigger("submit");
  await flushPromises();
}

describe("PasswordView", () => {
  beforeEach(() => vi.resetModules());

  it("does not send new passwords that do not match", async () => {
    const { wrapper, fetcher } = await mountPassword(() => Promise.resolve({ status: "ok" }));
    await fill(wrapper, "old", "Lawn-Mower-Sunrise-42", "Lawn-Mower-Sunrise-43");
    expect(wrapper.find("#confirm-error").text()).toBe("The new passwords don’t match.");
    expect(fetcher).not.toHaveBeenCalled();
  });

  it.each([
    ["WrongPassword", "#current-error"],
    ["TooManyTries", "#current-error"],
    ["WeakPassword", "#password-error"],
  ])("shows a %s refusal under %s", async (exc_type, field) => {
    const { wrapper } = await mountPassword(() => Promise.reject({ exc_type, messages: ["Refused."] }));
    await fill(wrapper, "old", "Lawn-Mower-Sunrise-42");
    expect(wrapper.find(field).text()).toBe("Refused.");
  });

  it("sends the old and new password and clears the form", async () => {
    const { wrapper, fetcher } = await mountPassword(() => Promise.resolve({ status: "ok" }));
    await fill(wrapper, "old", "Lawn-Mower-Sunrise-42");
    expect(fetcher.mock.calls[0][0]).toMatchObject({
      url: "portal.api.portal.update_password",
      method: "POST",
      params: { old_password: "old", new_password: "Lawn-Mower-Sunrise-42" },
    });
    expect(wrapper.findAll('input[type="password"]').map((input) => (input.element as HTMLInputElement).value)).toEqual(["", "", ""]);
  });
});
