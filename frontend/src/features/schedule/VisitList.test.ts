import { mount, RouterLinkStub } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";

vi.mock("vue-router", () => ({ useRoute: () => ({ query: {} }) }));

// jsdom has no IntersectionObserver. This one lets a test say the end of the list came into view.
let reportEnd: (isIntersecting: boolean) => void = () => {};
class FakeObserver {
  constructor(callback: (entries: { isIntersecting: boolean }[]) => void) {
    reportEnd = (isIntersecting) => callback([{ isIntersecting }]);
  }
  observe() {}
  disconnect() {}
}
vi.stubGlobal("IntersectionObserver", FakeObserver);
import type { Visit, VisitStatus } from "@/types";
import VisitList from "./VisitList.vue";

const visit = (id: string, month: string, status: VisitStatus): Visit => ({
  id,
  date: `1 ${month}`,
  isoDate: "2026-01-01",
  month,
  day: 1,
  timeWindow: "09:00–11:00",
  property: "24 Jacaranda Lane",
  service: "Lawn care",
  status,
  canSkip: false,
  canReschedule: false,
  rescheduleDates: [],
  request: null,
  hold: null, progress: null, isAhead: status === "Upcoming",
});

function render(visits: Visit[], hasMore = false, loading = false) {
  return mount(VisitList, {
    props: { visits, hasMore, loading, selectedId: "b" },
    global: { stubs: { RouterLink: RouterLinkStub } },
  });
}

describe("VisitList", () => {
  it("puts upcoming visits under Coming up, then the rest by month", () => {
    const wrapper = render([
      visit("a", "December 2026", "Upcoming"),
      visit("b", "December 2026", "Upcoming"),
      visit("c", "November 2026", "Completed"),
      visit("d", "November 2026", "Skipped"),
      visit("e", "October 2026", "Completed"),
    ]);
    const labels = wrapper.findAll("section > p").map((label) => label.text());
    expect(labels).toEqual(["Coming up", "November 2026", "October 2026"]);
    expect(wrapper.findAll("section")[1].findAll("article")).toHaveLength(2);
  });

  it("marks the selected visit", () => {
    const wrapper = render([visit("a", "May 2026", "Completed"), visit("b", "May 2026", "Completed")]);
    expect(wrapper.find('[data-visit-id="b"] a').attributes("aria-current")).toBe("true");
    expect(wrapper.find('[data-visit-id="a"] a').attributes("aria-current")).toBeUndefined();
  });

  it("asks for more when the end of the list comes into view and there are more", () => {
    const wrapper = render([visit("a", "May 2026", "Completed")], true);
    reportEnd(true);
    expect(wrapper.emitted("loadMore")).toHaveLength(1);
  });

  it("does not ask for more when there are no more, or while a page is loading", () => {
    const done = render([visit("a", "May 2026", "Completed")], false);
    reportEnd(true);
    expect(done.emitted("loadMore")).toBeUndefined();
    const busy = render([visit("a", "May 2026", "Completed")], true, true);
    reportEnd(true);
    expect(busy.emitted("loadMore")).toBeUndefined();
    expect(busy.text()).toContain("Loading older visits");
  });
});

describe("two properties", () => {
  it("names each visit's property, and leaves it out with only one", () => {
    const home = visit("a", "December 2026", "Upcoming");
    const other = { ...visit("b", "December 2026", "Upcoming"), property: "15 Second Avenue" };
    expect(render([home, other]).findAll('[data-testid="visit-property"]').map((line) => line.text())).toEqual(["24 Jacaranda Lane", "15 Second Avenue"]);
    expect(render([home]).find('[data-testid="visit-property"]').exists()).toBe(false);
  });
});
