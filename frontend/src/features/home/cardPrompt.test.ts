import { mount } from "@vue/test-utils";
import { afterEach, describe, expect, it } from "vitest";
import { HIDDEN_DAYS, isPromptSnoozed, snoozePrompt } from "./cardPrompt";
import SaveCardCard from "./SaveCardCard.vue";

const stubs = { "router-link": { template: "<a><slot /></a>" } };
const show = (hasBillingDay: boolean) => mount(SaveCardCard, { props: { prompt: { hasBillingDay } }, global: { stubs } });

afterEach(() => localStorage.clear());

describe("the Save your card prompt", () => {
  it("comes back after the hidden days", () => {
    snoozePrompt(1000);
    const day = 24 * 60 * 60 * 1000;
    expect(isPromptSnoozed(1000 + (HIDDEN_DAYS - 1) * day)).toBe(true);
    expect(isPromptSnoozed(1000 + HIDDEN_DAYS * day)).toBe(false);
  });

  it("names the billing day only when one is chosen", () => {
    expect(show(true).text()).toContain("on your billing day");
    expect(show(false).text()).toContain("when it is due");
  });

  it("hides on Not now and stays hidden", async () => {
    const card = show(true);
    await card.get('[data-testid="save-card-not-now"]').trigger("click");
    expect(card.find('[data-testid="save-card-prompt"]').exists()).toBe(false);
    expect(show(true).find('[data-testid="save-card-prompt"]').exists()).toBe(false);
  });

  it("shows nothing when the server does not ask", () => {
    const card = mount(SaveCardCard, { props: { prompt: null }, global: { stubs } });
    expect(card.text()).toBe("");
  });
});
