import type { CustomerNotification } from "@/types";

// How the notifications page reads (spec 049, the owner's mockups): chips, Today and Earlier, a short relative time,
// and for each kind its icon, its chip and the action under the row
export type NotificationGroup = { label: string; items: CustomerNotification[] };
export type Category = "visits" | "billing" | "offers" | "referrals" | "account";
type Kind = { icon: string; tone: string; category: Category; action: string };

export const CATEGORIES: { id: Category | "all"; label: string }[] = [
  { id: "all", label: "All" },
  { id: "visits", label: "Visits" },
  { id: "billing", label: "Billing" },
  { id: "offers", label: "Offers" },
  { id: "referrals", label: "Referrals" },
  { id: "account", label: "Account" },
];

const DAY_MS = 24 * 60 * 60 * 1000;
const startOfDay = (date: Date): number => new Date(date.getFullYear(), date.getMonth(), date.getDate()).getTime();

export function getGroupLabel(createdAt: string, now: Date): string {
  return new Date(createdAt).getTime() >= startOfDay(now) ? "Today" : "Earlier";
}

export function groupNotifications(items: CustomerNotification[], now: Date): NotificationGroup[] {
  const groups: NotificationGroup[] = ["Today", "Earlier"].map((label) => ({ label, items: [] }));
  for (const item of items) groups.find((group) => group.label === getGroupLabel(item.createdAt, now))!.items.push(item);
  return groups.filter((group) => group.items.length);
}

export function getRelativeTime(createdAt: string, now: Date): string {
  const created = new Date(createdAt);
  const days = Math.round((startOfDay(now) - startOfDay(created)) / DAY_MS);
  if (days === 1) return "Yesterday";
  if (days > 1 && days < 7) return `${days} days ago`;
  if (days >= 7) return created.toLocaleDateString("en-ZA", { day: "numeric", month: "short" });
  const minutes = Math.floor((now.getTime() - created.getTime()) / 60000);
  if (minutes < 1) return "Just now";
  return minutes < 60 ? `${minutes} min ago` : `${Math.floor(minutes / 60)} h ago`;
}

// The icon tile's colours come from the theme; red only for money that failed or is late
const VISIT = "bg-primary-soft text-primary";
const MONEY = "bg-stone-100 text-stone-700";
const ALERT = "bg-red-50 text-red-700";
const GOOD = "bg-emerald-50 text-emerald-700";
const KINDS: Record<string, Kind> = {
  visit_tomorrow: { icon: "calendar", tone: VISIT, category: "visits", action: "View visit" },
  visit_moved: { icon: "clock", tone: VISIT, category: "visits", action: "View visit" },
  visit_done: { icon: "check", tone: GOOD, category: "visits", action: "See photos" },
  visit_scheduled: { icon: "calendar", tone: VISIT, category: "visits", action: "View visits" },
  visit_skipped: { icon: "undo", tone: VISIT, category: "visits", action: "View visit" },
  visit_change_requested: { icon: "clock", tone: VISIT, category: "visits", action: "View visit" },
  visit_day_changed: { icon: "calendar", tone: "bg-accent-soft text-primary", category: "visits", action: "View schedule" },
  invoice_issued: { icon: "card", tone: MONEY, category: "billing", action: "Pay now" },
  payment_received: { icon: "check", tone: GOOD, category: "billing", action: "View receipt" },
  payment_failed: { icon: "card", tone: ALERT, category: "billing", action: "Update card" },
  invoice_overdue: { icon: "clock", tone: ALERT, category: "billing", action: "Pay now" },
  service_paused: { icon: "lock", tone: ALERT, category: "billing", action: "View payments" },
  quote_sent: { icon: "spark", tone: VISIT, category: "billing", action: "Review quote" },
  card_saved: { icon: "shield", tone: GOOD, category: "billing", action: "View card" },
  card_expiring: { icon: "card", tone: "bg-amber-50 text-amber-700", category: "billing", action: "Update card" },
  member_offer: { icon: "gift", tone: "bg-accent text-primary", category: "offers", action: "See offer" },
  referral_added: { icon: "user", tone: VISIT, category: "referrals", action: "Refer a friend" },
  referral_active: { icon: "star", tone: "bg-accent-soft text-primary", category: "referrals", action: "Refer a friend" },
  referral_reward: { icon: "gift", tone: GOOD, category: "referrals", action: "Refer a friend" },
  plan_started: { icon: "leaf", tone: GOOD, category: "account", action: "See my plan" },
  plan_changed: { icon: "leaf", tone: VISIT, category: "account", action: "See my plan" },
  billing_day_changed: { icon: "calendar", tone: MONEY, category: "account", action: "View payments" },
};

const UNKNOWN: Kind = { icon: "bell", tone: VISIT, category: "account", action: "Open" };
export const getKind = (kind: string): Kind => KINDS[kind] ?? UNKNOWN;

export function filterNotifications(items: CustomerNotification[], category: string): CustomerNotification[] {
  if (!CATEGORIES.some((chip) => chip.id === category) || category === "all") return items;
  return items.filter((item) => getKind(item.kind).category === category);
}

// The toast shows only a row that arrived after the list was first read: the newest unread one not seen before
export function getArrived(known: Set<string>, items: CustomerNotification[]): CustomerNotification | null {
  return items.find((item) => !item.isRead && !known.has(item.id)) ?? null;
}
