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

// A held visit reads On hold and is amber, whatever its status (spec 069). Else an Upcoming visit says where it really
// is (spec 072): never "Upcoming" once its day has passed or the crew has arrived
const PROGRESS = {
  confirming: { label: "Being confirmed", dot: "bg-primary/40", tone: "bg-primary-soft text-primary" },
  arrived: { label: "On site", dot: "bg-emerald-500", tone: "bg-emerald-50 text-emerald-800" },
};

const getProgress = (visit: Visit) => (!visit.hold && visit.progress ? PROGRESS[visit.progress] : null);

export const getVisitLabel = (visit: Visit) => (visit.hold ? "On hold" : (getProgress(visit)?.label ?? visit.status));
export const getVisitDot = (visit: Visit) => (visit.hold ? "bg-amber-500" : (getProgress(visit)?.dot ?? getStatusDot(visit.status)));
export const getVisitTone = (visit: Visit) => (visit.hold ? "bg-amber-100 text-amber-800" : (getProgress(visit)?.tone ?? getStatusTone(visit.status)));

// The sentence under a visit, or null when its status says enough
export function getProgressText(visit: Visit) {
  if (visit.hold || !visit.progress) return null;
  return visit.progress === "arrived" ? `The team arrived at ${visit.arrival}` : "We are confirming this visit";
}
