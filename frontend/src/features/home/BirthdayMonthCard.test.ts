import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import BirthdayMonthCard from "./BirthdayMonthCard.vue";

describe("BirthdayMonthCard", () => {
  it("names the month and the percent", () => {
    const wrapper = mount(BirthdayMonthCard, { props: { birthdayMonth: { month: "January", percent: 50 } } });
    expect(wrapper.text()).toContain("Happy birthday month ahead");
    expect(wrapper.text()).toContain("Your January invoice is 50% off.");
  });

  it("shows nothing when the customer is not eligible", () => {
    const wrapper = mount(BirthdayMonthCard, { props: { birthdayMonth: null } });
    expect(wrapper.find('[data-testid="birthday-month"]').exists()).toBe(false);
  });
});
