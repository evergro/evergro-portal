import type { VisitStatus } from "@/types";

// One place for the status colours: green completed, red skipped, yellow rescheduled, grey upcoming
export const STATUSES: VisitStatus[] = ["Completed", "Upcoming", "Skipped", "Rescheduled"];

const dotClasses: Record<VisitStatus, string> = {
  Completed: "bg-emerald-500",
  Upcoming: "bg-stone-400",
  Skipped: "bg-red-500",
  Rescheduled: "bg-accent",
};

const toneClasses: Record<VisitStatus, string> = {
  Completed: "bg-emerald-50 text-emerald-800",
  Upcoming: "bg-stone-100 text-stone-700",
  Skipped: "bg-red-50 text-red-700",
  Rescheduled: "bg-accent-soft text-primary",
};

export const getStatusDot = (status: VisitStatus) => dotClasses[status];
export const getStatusTone = (status: VisitStatus) => toneClasses[status];
