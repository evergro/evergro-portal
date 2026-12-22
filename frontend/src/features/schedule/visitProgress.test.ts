import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import type { Visit } from "@/types";
import ScheduleCalendar from "./ScheduleCalendar.vue";
import VisitList from "./VisitList.vue";
import { getProgressText, getVisitLabel } from "./visitStatus";

// jsdom has no IntersectionObserver
vi.stubGlobal("IntersectionObserver", class { observe() {} disconnect() {} });

const visit = (values: Partial<Visit>) =>
  ({ id: "SV-1", status: "Upcoming", progress: null, hold: null, isAhead: true, month: "December 2026", day: 22, ...values }) as Visit;

describe("an Upcoming visit that is not closed", () => {
  it("is being confirmed once its day has passed", () => {
    const passed = visit({ progress: "confirming", isAhead: false });
    expect(getVisitLabel(passed)).toBe("Being confirmed");
    expect(getProgressText(passed)).toBe("We are confirming this visit");
  });

  it("says when the team arrived", () => {
    const here = visit({ progress: "arrived", arrival: "09:10" });
    expect(getVisitLabel(here)).toBe("On site");
    expect(getProgressText(here)).toBe("The team arrived at 09:10");
  });

  it("keeps its hold words", () => {
    const held = visit({ progress: "confirming", hold: "passed", isAhead: false });
    expect(getVisitLabel(held)).toBe("On hold");
    expect(getProgressText(held)).toBeNull();
  });

  it("has its own dot and legend line in the calendar, so it does not read as completed", () => {
    const here = visit({ progress: "arrived", arrival: "09:10", isoDate: "2026-12-22" });
    const calendar = mount(ScheduleCalendar, {
      props: { month: "2026-12", firstMonth: "2026-12", lastMonth: "2027-01", visits: [here] },
      global: { stubs: { Select: true, AppCard: { template: "<div><slot /></div>" } } },
    });
    expect(calendar.get('[data-testid="calendar-legend"]').text()).toContain("On site");
  });

  it("is not listed under Coming up", () => {
    const list = mount(VisitList, {
      props: { visits: [visit({}), visit({ id: "SV-2", progress: "confirming", isAhead: false })], hasMore: false, loading: false },
      global: { stubs: { VisitCard: true } },
    });
    expect(list.findAll("section > p").map((heading) => heading.text())).toEqual(["Coming up", "December 2026"]);
  });
});
