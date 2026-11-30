import { createResource } from "frappe-ui";
import { config } from "@/config/env";
import { getBillingDay } from "@/services/api";
import type { BillingDay } from "@/types";

// The customer's payment date and whether they may change it now
export function useBillingDay() {
  return createResource<BillingDay>({
    url: `${config.apiPath}.get_billing_day`,
    method: "GET",
    auto: true,
    ...(config.useMockApi ? { resourceFetcher: getBillingDay } : {}),
  });
}

export function useUpdateBillingDay() {
  return createResource<BillingDay>({
    url: `${config.apiPath}.update_billing_day`,
    method: "POST",
    ...(config.useMockApi
      ? { resourceFetcher: async (params: { day: number }) => ({ day: params.day, canChange: false, reason: null, nextChangeOn: null }) }
      : {}),
  });
}

const SUFFIXES: Record<number, string> = { 1: "st", 2: "nd", 3: "rd" };

export function getOrdinal(day: number): string {
  const isTeen = day % 100 >= 11 && day % 100 <= 13;
  return `${day}${isTeen ? "th" : (SUFFIXES[day % 10] ?? "th")}`;
}

// The server stores 31 for the end of the month. The 29th, 30th and 31st all mean it
export const END_OF_MONTH = 31;

// "The 25th of every month", "The last day of every month", or what the customer gets when no day is set
export function describePaymentDate(day: number | null): string {
  if (!day) return "When each invoice is made";
  return day === END_OF_MONTH ? "The last day of every month" : `The ${getOrdinal(day)} of every month`;
}

// "1st of the month", or "Last day of the month" for the stored end of month day
export function describeBillingDay(day: number): string {
  return day === END_OF_MONTH ? "Last day of the month" : `${getOrdinal(day)} of the month`;
}

// The billing day for a date picked as YYYY-MM-DD. Read from the text, so no time zone can move the day
export function getBillingDayFromDate(isoDate: string): number {
  const day = Number(isoDate.slice(8, 10));
  return day > 28 ? END_OF_MONTH : day;
}

// The first date a customer can pick, as YYYY-MM-DD in their own time zone
export function getTomorrow(now: Date = new Date()): string {
  const tomorrow = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1);
  const pad = (value: number) => String(value).padStart(2, "0");
  return `${tomorrow.getFullYear()}-${pad(tomorrow.getMonth() + 1)}-${pad(tomorrow.getDate())}`;
}

function toIsoDate(date: Date): string {
  const pad = (value: number) => String(value).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

// The next date, today included, that falls on a billing day, as YYYY-MM-DD. The server does the same for invoices.
// End of month (31) is the last day of the month, and a day a month lacks never happens because the days stop at 28
export function getNextBillingDate(day: number, now: Date = new Date()): string {
  const lastDayOf = (year: number, month: number) => new Date(year, month + 1, 0).getDate();
  const dayIn = (year: number, month: number) => (day === END_OF_MONTH ? lastDayOf(year, month) : day);
  const thisMonth = new Date(now.getFullYear(), now.getMonth(), dayIn(now.getFullYear(), now.getMonth()));
  if (thisMonth >= new Date(now.getFullYear(), now.getMonth(), now.getDate())) return toIsoDate(thisMonth);
  const next = new Date(now.getFullYear(), now.getMonth() + 1, 1);
  return toIsoDate(new Date(next.getFullYear(), next.getMonth(), dayIn(next.getFullYear(), next.getMonth())));
}
