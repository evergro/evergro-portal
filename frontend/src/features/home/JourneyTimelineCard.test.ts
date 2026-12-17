import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import type { JourneyStep } from "@/types";
import JourneyTimelineCard from "./JourneyTimelineCard.vue";

const step = (id: JourneyStep["id"], state: JourneyStep["state"], detail = "", link: string | null = null): JourneyStep => ({ id, label: id, detail, state, link });
const stubs = { "router-link": { template: "<a><slot /></a>" } };

describe("JourneyTimelineCard", () => {
  it("marks each step done, current or upcoming from the server's state", () => {
    const timeline = [step("enquiry", "done"), step("quote", "done"), step("signUp", "current", "Add a card"), step("firstVisit", "upcoming"), step("firstInvoice", "upcoming")];
    const wrapper = mount(JourneyTimelineCard, { props: { timeline }, global: { stubs } });
    const states = ["enquiry", "quote", "signUp", "firstVisit", "firstInvoice"].map((id) => wrapper.get(`[data-testid="journey-${id}"]`).attributes("data-state"));
    expect(states).toEqual(["done", "done", "current", "upcoming", "upcoming"]);
    expect(wrapper.text()).toContain("What happens next");
    expect(wrapper.text()).toContain("Add a card");
  });
  it("links only the step to act on", () => {
    const timeline = [step("enquiry", "done", "", "/portal/old"), step("firstVisit", "current", "Tuesday 5 May", "/portal/schedule"), step("firstInvoice", "upcoming", "", "/portal/account/payments")];
    const wrapper = mount(JourneyTimelineCard, { props: { timeline }, global: { stubs } });
    expect(wrapper.find('[data-testid="journey-firstVisit-link"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="journey-enquiry-link"]').exists()).toBe(false);
    expect(wrapper.find('[data-testid="journey-firstInvoice-link"]').exists()).toBe(false);
  });
  it("shows nothing when the journey is done", () => {
    const wrapper = mount(JourneyTimelineCard, { props: { timeline: null }, global: { stubs } });
    expect(wrapper.find('[data-testid="journey-timeline"]').exists()).toBe(false);
  });
});
