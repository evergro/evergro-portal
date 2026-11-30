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

const SUFFIXES: Record<number, string> = { 1: "st", 2: "nd", 3: "rd" };

export function getOrdinal(day: number): string {
  const isTeen = day % 100 >= 11 && day % 100 <= 13;
  return `${day}${isTeen ? "th" : (SUFFIXES[day % 10] ?? "th")}`;
}

// "The 25th of every month", or what the customer gets when no day is set
export function describePaymentDate(day: number | null): string {
  return day ? `The ${getOrdinal(day)} of every month` : "When each invoice is made";
}
