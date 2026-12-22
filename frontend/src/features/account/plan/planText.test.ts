import { describe, expect, it } from "vitest";
import type { ChangeChoice } from "@/types";
import { frequencyText, groupByFrequency, monthsText, packageTitle } from "./planText";

const choice = (name: string, frequency: ChangeChoice["frequency"], visitsPerMonth: number): ChangeChoice => ({ package: name, name, frequency, visitsPerMonth, perMonth: 100, isCurrent: false });

describe("plan text", () => {
  it("groups the choices by how often, in the order they arrive", () => {
    const groups = groupByFrequency([choice("A - Weekly", "Weekly", 4), choice("B - Weekly", "Weekly", 4), choice("A - Biweekly", "Fortnightly", 2)]);
    expect(groups.map((group) => group.title)).toEqual(["Every week, 4 visits a month", "Every 2 weeks, 2 visits a month"]);
    expect(groups[0].choices).toHaveLength(2);
  });

  it("drops the frequency the package name already ends with", () => {
    expect(packageTitle(choice("Standard Yard Maintenance - Biweekly", "Fortnightly", 2))).toBe("Standard Yard Maintenance");
    expect(packageTitle(choice("Garden", "Weekly", 4))).toBe("Garden");
  });

  it("writes months and frequency in plain words", () => {
    expect(monthsText(1)).toBe("1 month");
    expect(monthsText(3)).toBe("3 months");
    expect(frequencyText("Weekly")).toBe("Every week");
  });
});
