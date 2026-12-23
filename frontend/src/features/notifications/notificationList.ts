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

// The event catalogue of the owner's mockup source (`specs/assets/MVP Customer Web App`, notificationApi.ts): each
// kind's icon, tone, chip and action label. The title, body and link come from the server's row.
// Changes from the mockup (owner, 2026-12-05): Quote sent reads "Review quote" and opens the quote link page; Payment
// failed opens the checkout for its invoice, where paying with a new card saves it.
const TONES = {
  info: "bg-primary-soft text-primary",
  success: "bg-emerald-100 text-emerald-800",
  warning: "bg-accent text-primary",
  danger: "bg-red-100 text-red-700",
};
const kind = (icon: string, tone: keyof typeof TONES, category: Category, action: string): Kind => ({ icon, tone: TONES[tone], category, action });
const KINDS: Record<string, Kind> = {
  visit_tomorrow: kind("calendar", "info", "visits", "View visit"),
  visit_done: kind("check", "success", "visits", "See photos"),
  visit_moved: kind("clock", "info", "visits", "View visit"),
  visit_scheduled: kind("calendar", "info", "visits", "See schedule"),
  visit_skipped: kind("calendar", "info", "visits", "View visit"),
  visit_change_requested: kind("clock", "info", "visits", "View visit"),
  visit_day_changed: kind("calendar", "info", "visits", "See schedule"),
  quote_sent: kind("spark", "info", "account", "Review quote"),
  plan_started: kind("leaf", "success", "account", "View plan"),
  plan_changed: kind("leaf", "info", "account", "View plan"),
  price_change: kind("card", "info", "account", "View plan"),
  invoice_issued: kind("card", "info", "billing", "Pay now"),
  payment_received: kind("check", "success", "billing", "View transactions"),
  card_saved: kind("card", "success", "billing", "View card"),
  payment_failed: kind("card", "danger", "billing", "Update card"),
  invoice_overdue: kind("clock", "warning", "billing", "Pay now"),
  service_paused: kind("lock", "danger", "billing", "Pay now"),
  billing_day_changed: kind("calendar", "info", "billing", "View payments"),
  card_expiring: kind("card", "warning", "billing", "Update card"),
  sign_up_reminder: kind("card", "warning", "billing", "Finish sign-up"),
  member_offer: kind("gift", "info", "offers", "See offer"),
  referral_added: kind("user", "info", "referrals", "View referrals"),
  referral_active: kind("check", "success", "referrals", "View referrals"),
  referral_reward: kind("gift", "success", "referrals", "View rewards"),
};

const UNKNOWN: Kind = kind("bell", "info", "account", "Open");
export const getKind = (kind: string): Kind => KINDS[kind] ?? UNKNOWN;

export function filterNotifications(items: CustomerNotification[], category: string): CustomerNotification[] {
  if (!CATEGORIES.some((chip) => chip.id === category) || category === "all") return items;
  return items.filter((item) => getKind(item.kind).category === category);
}

// The toast shows only a row that arrived after the list was first read: the newest unread one not seen before
export function getArrived(known: Set<string>, items: CustomerNotification[]): CustomerNotification | null {
  return items.find((item) => !item.isRead && !known.has(item.id)) ?? null;
}
