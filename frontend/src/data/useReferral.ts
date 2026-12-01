import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import { getReferral } from "@/services/api";
import type { FriendStatus, ReferralSummary } from "@/types";

// The customer's code and link, each friend's status and the discount they add up to
export function useReferral() {
  return createResource<ReferralSummary>({
    url: `${config.apiPath}.get_referral`,
    method: "POST",
    auto: true,
    ...(config.useMockApi ? { resourceFetcher: getReferral } : {}),
  });
}

export const getFriendNote = (status: FriendStatus): string =>
  ({
    Pending: "Not started",
    Active: "Active",
    Paused: "Invoice overdue",
    Ended: "Left",
  })[status];

export const getFriendBadgeClass = (status: FriendStatus): string =>
  status === "Active" ? "bg-emerald-100 text-emerald-800" : status === "Paused" ? "bg-amber-100 text-amber-800" : "bg-stone-100 text-stone-600";

export const getRemainingFriends = (summary: Pick<ReferralSummary, "percentPerFriend" | "maxPercent" | "currentPercent">): number =>
  summary.percentPerFriend > 0 ? Math.ceil(Math.max(0, summary.maxPercent - summary.currentPercent) / summary.percentPerFriend) : 0;

export type ShareResult = "shared" | "copied" | "cancelled";

export const getReferralLink = (summary: Pick<ReferralSummary, "url">): string => (/^https?:\/\//.test(summary.url) ? summary.url : `https://${summary.url}`);

// Opens the phone's own share sheet; copies the link only where there is none (desktop)
export async function shareReferral(summary: Pick<ReferralSummary, "url" | "code">): Promise<ShareResult> {
  const link = getReferralLink(summary);
  if (!navigator.share) {
    await navigator.clipboard?.writeText(link);
    return "copied";
  }
  try {
    await navigator.share({
      title: "Evergro Landscapers",
      text: `I use Evergro Landscapers for my lawn and I love it. Use my code ${summary.code} and your first cut is free.`,
      url: link,
    });
    return "shared";
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") return "cancelled";
    throw error;
  }
}
