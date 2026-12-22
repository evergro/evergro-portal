import type { Visit, VisitStatus } from "@/types";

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

// A held visit reads On hold and is amber, whatever its status (spec 069)
export const getVisitLabel = (visit: Visit) => (visit.hold ? "On hold" : visit.status);
export const getVisitDot = (visit: Visit) => (visit.hold ? "bg-amber-500" : getStatusDot(visit.status));
export const getVisitTone = (visit: Visit) => (visit.hold ? "bg-amber-100 text-amber-800" : getStatusTone(visit.status));
