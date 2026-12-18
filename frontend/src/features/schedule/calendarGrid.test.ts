import { describe, expect, it } from "vitest";
import {
  addMonths,
  clampMonth,
  getMonthGrid,
  getMonthLabel,
  getMonthsInYear,
  getToday,
  getYears,
  isMonth,
} from "./calendarGrid";
import { getStatusDot } from "./visitStatus";

const blanks = (month: string) => getMonthGrid(month).filter((cell) => cell === null).length;
const days = (month: string) => getMonthGrid(month).filter(Boolean).length;

describe("getMonthGrid", () => {
  it("has 28 days in February 2026 and 29 in leap year February 2024", () => {
    expect(days("2026-02")).toBe(28);
    expect(days("2024-02")).toBe(29);
  });

  it("has 31 days in a 31-day month", () => {
    expect(days("2026-12")).toBe(31);
    expect(getMonthGrid("2026-12").at(-1)).toEqual({ iso: "2026-12-31", day: 31 });
  });

  it("starts weeks on Monday, so day 1 sits under its weekday", () => {
    expect(blanks("2026-06")).toBe(0); // 1 June 2026 is a Monday
    expect(blanks("2025-06")).toBe(6); // 1 June 2025 is a Sunday
    expect(blanks("2026-11")).toBe(6); // 1 November 2026 is a Sunday
    expect(blanks("2026-10")).toBe(3); // 1 October 2026 is a Thursday
  });
});

describe("months", () => {
  it("adds months across a year", () => {
    expect(addMonths("2026-12", 1)).toBe("2027-01");
    expect(addMonths("2026-01", -1)).toBe("2025-12");
  });

  it("keeps a month between the first and last month", () => {
    expect(clampMonth("2024-01", "2025-03", "2026-12")).toBe("2025-03");
    expect(clampMonth("2027-05", "2025-03", "2026-12")).toBe("2026-12");
    expect(clampMonth("2026-06", "2025-03", "2026-12")).toBe("2026-06");
  });

  it("lists the years newest first and only the months in range", () => {
    expect(getYears("2024-11", "2026-01")).toEqual([2026, 2025, 2024]);
    expect(getMonthsInYear(2024, "2024-11", "2026-01")).toEqual(["2024-11", "2024-12"]);
    expect(getMonthsInYear(2026, "2024-11", "2026-01")).toEqual(["2026-01"]);
  });

  it("checks month text and names the month", () => {
    expect(isMonth("2026-11")).toBe(true);
    expect(isMonth("2026-13")).toBe(false);
    expect(isMonth(undefined)).toBe(false);
    expect(getMonthLabel("2026-11")).toBe("November 2026");
  });

  it("gives today in local time", () => {
    expect(getToday(new Date(2026, 10, 28, 23, 30))).toBe("2026-11-28");
  });
});

describe("status dots", () => {
  it("are green, grey, red and yellow", () => {
    expect(getStatusDot("Completed")).toBe("bg-emerald-500");
    expect(getStatusDot("Upcoming")).toBe("bg-stone-400");
    expect(getStatusDot("Skipped")).toBe("bg-red-500");
    expect(getStatusDot("Rescheduled")).toBe("bg-accent");
  });
});
