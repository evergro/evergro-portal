import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import UserAvatar from "./UserAvatar.vue";

describe("UserAvatar", () => {
  it("lets the initials box fit its letters so they sit in the middle of the circle", () => {
    const wrapper = mount(UserAvatar, { props: { avatar: "ET" } });
    const classes = wrapper.find("div").classes().join(" ");
    expect(wrapper.text()).toBe("ET");
    expect(classes).toContain("[&>div>div]:!w-auto");
    expect(classes).toContain("[&>div>div]:!h-auto");
  });
});
