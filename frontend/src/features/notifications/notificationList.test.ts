import { describe, expect, it } from "vitest";
import { getSocketUrl } from "@/data/useNotificationRealtime";
import type { CustomerNotification } from "@/types";
import { filterNotifications, getArrived, getKind, getRelativeTime, groupNotifications } from "./notificationList";

const now = new Date(2026, 11, 3, 18, 0);
const at = (days: number, hours = 0) => new Date(now.getTime() - (days * 24 + hours) * 3600000).toISOString();
const item = (id: string, createdAt: string, kind = "visit_done", isRead = false): CustomerNotification => ({
  id,
  kind,
  title: "Visit completed",
  body: "",
  link: "/portal",
  isRead,
  createdAt,
});

describe("the notifications page", () => {
  it("groups into Today and Earlier, leaving out empty groups", () => {
    const groups = groupNotifications([item("a", at(0, 2)), item("b", at(3)), item("c", at(12))], now);
    expect(groups.map((group) => [group.label, group.items.map((row) => row.id)])).toEqual([
      ["Today", ["a"]],
      ["Earlier", ["b", "c"]],
    ]);
    expect(groupNotifications([item("c", at(12))], now).map((group) => group.label)).toEqual(["Earlier"]);
  });

  it("yesterday evening is Earlier, not Today", () => {
    expect(groupNotifications([item("a", at(0, 19))], now)[0].label).toBe("Earlier");
  });

  it("says how long ago, as the mockup does", () => {
    expect(getRelativeTime(at(0), now)).toBe("Just now");
    expect(getRelativeTime(new Date(now.getTime() - 35 * 60000).toISOString(), now)).toBe("35 min ago");
    expect(getRelativeTime(at(0, 3), now)).toBe("3 h ago");
    expect(getRelativeTime(at(0, 20), now)).toBe("Yesterday");
    expect(getRelativeTime(at(4), now)).toBe("4 days ago");
  });

  it("gives every kind an icon, a chip and an action, and an unknown kind the bell", () => {
    expect(getKind("payment_failed")).toMatchObject({ category: "billing", action: "Update card" });
    expect(getKind("quote_sent").action).toBe("Review quote");
    expect(getKind("visit_done").action).toBe("See photos");
    expect(getKind("something_new").icon).toBe("bell");
  });

  it("filters by chip; All and an unknown chip show everything", () => {
    const items = [item("a", at(0), "visit_done"), item("b", at(0), "invoice_issued"), item("c", at(0), "member_offer")];
    expect(filterNotifications(items, "billing").map((row) => row.id)).toEqual(["b"]);
    expect(filterNotifications(items, "offers").map((row) => row.id)).toEqual(["c"]);
    expect(filterNotifications(items, "all")).toHaveLength(3);
    expect(filterNotifications(items, "nonsense")).toHaveLength(3);
  });
});

describe("the desktop toast", () => {
  it("shows the newest unread row that was not in the list before", () => {
    const items = [item("new", at(0)), item("old", at(0)), item("read", at(0), "visit_done", true)];
    expect(getArrived(new Set(["old"]), items)?.id).toBe("new");
    expect(getArrived(new Set(["new", "old"]), items)).toBeNull();
    expect(getArrived(new Set(["old"]), [item("read", at(0), "visit_done", true)])).toBeNull();
  });

  it("connects to the page's origin behind a proxy, and to the socket.io port on the development server", () => {
    const location = { protocol: "https:", hostname: "erp.example.co.za", origin: "https://erp.example.co.za" };
    expect(getSocketUrl(location, "erp.example.co.za")).toBe("https://erp.example.co.za/erp.example.co.za");
    const dev = { protocol: "http:", hostname: "evergro.local", origin: "http://evergro.local:8000" };
    expect(getSocketUrl(dev, "evergro.local", 9000)).toBe("http://evergro.local:9000/evergro.local");
  });
});
