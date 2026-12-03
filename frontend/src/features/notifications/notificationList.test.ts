import { describe, expect, it } from "vitest";
import type { CustomerNotification } from "@/types";
import { getKindStyle, getRelativeTime, groupNotifications } from "./notificationList";

const now = new Date(2026, 11, 3, 18, 0);
const at = (days: number, hours = 0) => new Date(now.getTime() - (days * 24 + hours) * 3600000).toISOString();
const item = (id: string, createdAt: string): CustomerNotification => ({
  id,
  kind: "visit_done",
  title: "Visit completed",
  body: "",
  link: "/portal",
  isRead: false,
  createdAt,
});

describe("the bell's list", () => {
  it("groups into Today, This week and Earlier, leaving out empty groups", () => {
    const groups = groupNotifications([item("a", at(0, 2)), item("b", at(3)), item("c", at(12))], now);
    expect(groups.map((group) => [group.label, group.items.map((row) => row.id)])).toEqual([
      ["Today", ["a"]],
      ["This week", ["b"]],
      ["Earlier", ["c"]],
    ]);
    expect(groupNotifications([item("c", at(12))], now).map((group) => group.label)).toEqual(["Earlier"]);
  });

  it("yesterday evening is this week, not today", () => {
    expect(groupNotifications([item("a", at(0, 19))], now)[0].label).toBe("This week");
  });

  it("says how long ago, short", () => {
    expect(getRelativeTime(at(0), now)).toBe("Just now");
    expect(getRelativeTime(new Date(now.getTime() - 5 * 60000).toISOString(), now)).toBe("5m ago");
    expect(getRelativeTime(at(0, 2), now)).toBe("2h ago");
    expect(getRelativeTime(at(4), now)).toBe("4d ago");
  });

  it("gives every kind an icon and an unknown kind the bell", () => {
    expect(getKindStyle("visit_done").icon).toBe("check");
    expect(getKindStyle("something_new").icon).toBe("bell");
  });
});
