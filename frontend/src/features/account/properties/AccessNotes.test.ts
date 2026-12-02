import { flushPromises, mount } from "@vue/test-utils";
import { setConfig } from "frappe-ui";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { Property } from "@/types";

const property: Property = {
  id: "ADDR-1",
  address: "24 Jacaranda Lane, Johannesburg",
  photo: null,
  lastVisit: null,
  plans: [],
  accessNotes: "Gate code 4521",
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

async function mountNotes(result: () => Promise<unknown>) {
  const fetcher = vi.fn((_options: { url: string; method: string; params: unknown }) => result());
  setConfig("resourceFetcher", fetcher);
  const { default: AccessNotes } = await import("./AccessNotes.vue");
  const wrapper = mount(AccessNotes, { props: { property } });
  await wrapper.find("button").trigger("click");
  return { wrapper, fetcher };
}

describe("AccessNotes", () => {
  beforeEach(() => vi.resetModules());

  it("starts editing with the saved notes", async () => {
    const { wrapper } = await mountNotes(() => Promise.resolve(property));
    expect((wrapper.find("textarea").element as HTMLTextAreaElement).value).toBe("Gate code 4521");
  });

  it("sends the notes for this property and hands back what the server saved", async () => {
    const saved = { ...property, accessNotes: "Gate code 9999" };
    const { wrapper, fetcher } = await mountNotes(() => Promise.resolve(saved));
    await wrapper.find("textarea").setValue("Gate code 9999");
    await wrapper.find("form").trigger("submit");
    await flushPromises();
    expect(fetcher.mock.calls[0][0]).toMatchObject({
      url: "portal.api.portal.update_access_notes",
      method: "POST",
      params: { property_id: "ADDR-1", notes: "Gate code 9999" },
    });
    expect(wrapper.emitted("saved")?.[0]).toEqual([saved]);
    expect(wrapper.find("textarea").exists()).toBe(false);
  });

  it("shows a refusal under the notes and keeps what was typed", async () => {
    const { wrapper } = await mountNotes(() => Promise.reject({ messages: ["Keep the access notes to 500 characters."] }));
    await wrapper.find("textarea").setValue("Too long");
    await wrapper.find("form").trigger("submit");
    await flushPromises();
    expect(wrapper.find("#access-notes-error").text()).toBe("Keep the access notes to 500 characters.");
    expect((wrapper.find("textarea").element as HTMLTextAreaElement).value).toBe("Too long");
  });
});
