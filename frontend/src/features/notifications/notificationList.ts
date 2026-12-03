import type { CustomerNotification } from "@/types";

// How the bell's list reads (spec 044, the owner's mockup): Today, This week, Earlier, and a short relative time
export type NotificationGroup = { label: string; items: CustomerNotification[] };

const DAY_MS = 24 * 60 * 60 * 1000;
const WEEK_DAYS = 7;

const startOfDay = (date: Date): number => new Date(date.getFullYear(), date.getMonth(), date.getDate()).getTime();

export function getGroupLabel(createdAt: string, now: Date): string {
  const created = new Date(createdAt);
  const today = startOfDay(now);
  if (created.getTime() >= today) return "Today";
  return created.getTime() >= today - (WEEK_DAYS - 1) * DAY_MS ? "This week" : "Earlier";
}

export function groupNotifications(items: CustomerNotification[], now: Date): NotificationGroup[] {
  const groups: NotificationGroup[] = ["Today", "This week", "Earlier"].map((label) => ({ label, items: [] }));
  for (const item of items) groups.find((group) => group.label === getGroupLabel(item.createdAt, now))!.items.push(item);
  return groups.filter((group) => group.items.length);
}

export function getRelativeTime(createdAt: string, now: Date): string {
  const minutes = Math.floor((now.getTime() - new Date(createdAt).getTime()) / 60000);
  if (minutes < 1) return "Just now";
  if (minutes < 60) return `${minutes}m ago`;
  if (minutes < 24 * 60) return `${Math.floor(minutes / 60)}h ago`;
  const days = Math.floor(minutes / (24 * 60));
  if (days < 30) return `${days}d ago`;
  return new Date(createdAt).toLocaleDateString("en-ZA", { day: "numeric", month: "short" });
}

// The icon and its colours for each kind, from the theme only. An unknown kind still shows the bell
const KINDS: Record<string, { icon: string; tone: string }> = {
  visit_tomorrow: { icon: "calendar", tone: "bg-primary-soft text-primary" },
  visit_moved: { icon: "calendar", tone: "bg-accent-soft text-primary" },
  visit_done: { icon: "check", tone: "bg-emerald-100 text-emerald-700" },
  invoice_issued: { icon: "card", tone: "bg-stone-100 text-stone-700" },
  payment_received: { icon: "check", tone: "bg-emerald-50 text-emerald-700" },
  member_offer: { icon: "gift", tone: "bg-amber-100 text-amber-700" },
  referral_added: { icon: "user", tone: "bg-primary-soft text-primary" },
  referral_active: { icon: "star", tone: "bg-accent-soft text-primary" },
};

export const getKindStyle = (kind: string) => KINDS[kind] ?? { icon: "bell", tone: "bg-primary-soft text-primary" };
