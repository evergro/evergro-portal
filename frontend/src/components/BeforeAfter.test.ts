import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import BeforeAfter from "./BeforeAfter.vue";

describe("BeforeAfter", () => {
  it("pulses each photo until it has loaded", async () => {
    const wrapper = mount(BeforeAfter, { props: { before: "/before.jpg", after: "/after.jpg" } });
    const [before, after] = wrapper.findAll("figure");
    expect(before.classes()).toContain("animate-pulse");
    expect(after.classes()).toContain("animate-pulse");

    await wrapper.find('img[alt^="Garden before"]').trigger("load");
    expect(before.classes()).not.toContain("animate-pulse");
    expect(after.classes()).toContain("animate-pulse");
  });

  it("pulses again when the photos change", async () => {
    const wrapper = mount(BeforeAfter, { props: { before: "/before.jpg", after: "/after.jpg" } });
    await wrapper.find('img[alt^="Garden before"]').trigger("load");
    await wrapper.setProps({ before: "/other-before.jpg" });
    expect(wrapper.find("figure").classes()).toContain("animate-pulse");
  });

  it("stops pulsing when a photo fails to load", async () => {
    const wrapper = mount(BeforeAfter, { props: { before: "/missing.jpg", after: "/after.jpg" } });
    await wrapper.find('img[alt^="Garden before"]').trigger("error");
    expect(wrapper.find("figure").classes()).not.toContain("animate-pulse");
    expect(wrapper.find('img[alt^="Garden before"]').classes()).toContain("opacity-0");
  });
});

describe("BeforeAfter alt text and loading", () => {
  it("keeps the visit wording and eager loading by default", () => {
    const wrapper = mount(BeforeAfter, { props: { before: "/b.jpg", after: "/a.jpg" } });
    expect(wrapper.find("img").attributes("alt")).toBe("Garden before the service");
    expect(wrapper.find("img").attributes("loading")).toBeUndefined();
  });
});
