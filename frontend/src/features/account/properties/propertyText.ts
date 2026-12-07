import type { PlanStatus, PropertyPlan } from "@/types";

// The customer's words for ERPNext's subscription statuses
const statusLabels: Record<PlanStatus, string> = {
  Trialling: "Trial",
  Active: "Active",
  "Past Due Date": "Payment overdue",
  Unpaid: "Unpaid",
};

const statusTones: Record<PlanStatus, string> = {
  Trialling: "bg-accent-soft text-primary",
  Active: "bg-emerald-50 text-emerald-800",
  "Past Due Date": "bg-red-50 text-red-700",
  Unpaid: "bg-red-50 text-red-700",
};

export const getStatusLabel = (status: PlanStatus) => statusLabels[status];
export const getStatusTone = (status: PlanStatus) => statusTones[status];

// A plan that needs paying, so the list can flag it before the property is opened
export const getPlanNeedingPayment = (plans: PropertyPlan[]) =>
  plans.find((plan) => plan.status === "Unpaid" || plan.status === "Past Due Date");

// "66 HF Verwoerd St, Heidelberg" is set as a street headline over the suburb or city
export function splitAddress(address: string): { street: string; area: string } {
  const [street, ...rest] = address.split(", ");
  return { street, area: rest.join(", ") };
}

// How often, only when the plan's name does not say it already: "Essential package, weekly" is not followed by
// "Weekly" (spec 040 walk-through, spec 041)
export function getPlanFrequency(plan: Pick<PropertyPlan, "name" | "frequency">): string | null {
  if (!plan.frequency) return null;
  const name = plan.name.toLowerCase();
  // "Standard Yard Maintenance - Biweekly" says "Every 2 weeks" (spec 060)
  const words = plan.frequency === "Every 2 weeks" ? ["every 2 weeks", "biweekly"] : [plan.frequency.toLowerCase()];
  return words.some((word) => name.includes(word)) ? null : plan.frequency;
}
