import { createResource } from "frappe-ui";
import type { AlsoNotify, CancelInfo, ChangeOptions, ChangePreview, PauseOptions, PlanCard, PlanPause } from "@/types";

// Pause, change plan and cancel (spec 061 Phase 6). The server takes the customer from the session
const url = (method: string) => `portal.api.plan.${method}`;

export const usePlans = () => createResource<PlanCard[]>({ url: url("get_plans"), method: "GET", auto: true });

export const usePauseOptions = (subscription: string) =>
  createResource<PauseOptions>({ url: url("get_pause_options"), method: "GET", params: { subscription }, auto: true });

export const usePausePlan = () => createResource<PlanPause | null>({ url: url("pause_plan"), method: "POST" });

export const useConfirmResume = () => createResource<PlanPause | null>({ url: url("confirm_resume"), method: "POST" });

export const useCancelPause = () => createResource<PlanPause | null>({ url: url("cancel_pause"), method: "POST" });

export const useResumeEarly = () => createResource<PlanPause | null>({ url: url("resume_pause_early"), method: "POST" });

export const useSaveAlsoNotify = () => createResource<AlsoNotify | null>({ url: url("save_also_notify"), method: "POST" });

export const useChangeOptions = (subscription: string) =>
  createResource<ChangeOptions>({ url: url("get_change_options"), method: "GET", params: { subscription }, auto: true });

export const useChangePreview = () => createResource<ChangePreview>({ url: url("get_change_preview"), method: "GET" });

export const useChangePlan = () => createResource<ChangePreview>({ url: url("change_plan"), method: "POST" });

export const useCancelInfo = (subscription: string) =>
  createResource<CancelInfo>({ url: url("get_cancel_info"), method: "GET", params: { subscription }, auto: true });

export const useCancelPlan = () => createResource<CancelInfo>({ url: url("cancel_plan"), method: "POST" });

// "R1 250" for whole rand, "R1 250.50" otherwise, as the portal's other screens write it
export function formatRand(amount: number): string {
  const text = Number.isInteger(amount) ? String(amount) : amount.toFixed(2);
  return `R${text.replace(/\B(?=(\d{3})+(?!\d))/g, " ")}`;
}

export const getPlanQuery = (route: { query: Record<string, unknown> }): string => (typeof route.query.plan === "string" ? route.query.plan : "");
