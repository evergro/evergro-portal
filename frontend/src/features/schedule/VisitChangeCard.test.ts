import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import type { Visit } from "@/types";

const skip = { submit: vi.fn(() => Promise.resolve({})), loading: false, error: null };
const move = { submit: vi.fn(() => Promise.resolve({})), loading: false, error: null };
vi.mock("@/data/useVisits", () => ({ useSkipVisit: () => skip, useRequestReschedule: () => move }));
vi.mock("frappe-ui", () => ({ Dialog: { props: ["open"], template: "<div v-if=\"open\"><slot /></div>" } }));
import VisitChangeCard from "./VisitChangeCard.vue";

const base: Visit = {
  id: "SV-1",
  date: "Tuesday 8 December",
  isoDate: "2026-12-08",
  month: "December 2026",
  day: 8,
  timeWindow: "09:00–11:00",
  property: "3 Skip Street",
  service: "Lawn care",
  status: "Upcoming",
  canSkip: true,
  canReschedule: true,
  rescheduleDates: [{ isoDate: "2026-12-10", label: "Thursday 10 December" }],
  request: null,
  hold: null, progress: null, isAhead: true,
};
const render = (values: Partial<Visit>) => mount(VisitChangeCard, { props: { visit: { ...base, ...values } }, global: { stubs: { teleport: true } } });
const has = (wrapper: ReturnType<typeof render>, id: string) => wrapper.find(`[data-testid="${id}"]`).exists();

describe("VisitChangeCard", () => {
  it("offers both changes well before the visit", () => {
    const wrapper = render({});
    expect(has(wrapper, "visit-move")).toBe(true);
    expect(has(wrapper, "visit-skip")).toBe(true);
    expect(has(wrapper, "visit-change-too-late")).toBe(false);
  });

  it("says why only skip is left close to the visit", () => {
    const wrapper = render({ canReschedule: false, rescheduleDates: [] });
    expect(has(wrapper, "visit-move")).toBe(false);
    expect(has(wrapper, "visit-change-too-late")).toBe(true);
  });

  it("shows nothing once the visit can no longer change", () => {
    expect(render({ canSkip: false, canReschedule: false, status: "Skipped" }).text()).toBe("");
  });

  it("shows a waiting request with the date asked for", () => {
    const request = { state: "Reschedule requested" as const, requestedDate: "Thursday 10 December", note: null, declineReason: null };
    const wrapper = render({ canReschedule: false, request });
    expect(wrapper.find('[data-testid="visit-request-waiting"]').text()).toContain("Waiting for us to confirm");
    expect(wrapper.text()).toContain("Thursday 10 December");
    expect(has(wrapper, "visit-change-too-late")).toBe(false);
  });

  it("shows the reason a move was declined", () => {
    const request = { state: "Reschedule declined" as const, requestedDate: "Thursday 10 December", note: null, declineReason: "The crew is full." };
    expect(render({ request }).find('[data-testid="visit-request-declined"]').text()).toContain("The crew is full.");
  });

  it("skips after the customer confirms", async () => {
    const wrapper = render({});
    await wrapper.find('[data-testid="visit-skip"]').trigger("click");
    expect(wrapper.text()).toContain("Skip this visit?");
    await wrapper.findAll("button").find((button) => button.text() === "Skip visit")!.trigger("click");
    expect(skip.submit).toHaveBeenCalledWith({ visit_id: "SV-1" });
  });
});
