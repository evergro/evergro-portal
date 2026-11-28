import { mount, RouterLinkStub } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";

vi.mock("vue-router", () => ({ useRoute: () => ({ query: {} }) }));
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
});

function render(visits: Visit[], hasMore = false) {
  return mount(VisitList, {
    props: { visits, hasMore, loading: false, selectedId: "b" },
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

  it("shows Show more only when there are more pages", async () => {
    expect(render([visit("a", "May 2026", "Completed")]).text()).not.toContain("Show more");
    const wrapper = render([visit("a", "May 2026", "Completed")], true);
    await wrapper.find("button").trigger("click");
    expect(wrapper.emitted("loadMore")).toHaveLength(1);
  });
});
