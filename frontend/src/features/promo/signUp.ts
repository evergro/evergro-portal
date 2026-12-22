import type { OfferSignUp } from "@/types";

// The details step of a priced offer signs the visitor up (spec 029). The browser checks only what a person can fix at
// once; the server checks everything again, the password's strength too, and its message is shown as it comes.
export const MINIMUM_PASSWORD_LENGTH = 8;

export interface ContactForm {
  name: string;
  phone: string;
  email: string;
  consent: boolean;
}

// The details step, the same for everyone (spec 048 Decision 4)
export function getContactError(form: ContactForm): string {
  if (!form.name.trim()) return "Please tell us your name.";
  if (!form.phone.trim()) return "Enter your mobile number, like 082 123 4567.";
  if (!/^\S+@\S+\.\S+$/.test(form.email.trim())) return "Enter a valid email address.";
  if (!form.consent) return "Please tick the box so we may contact you.";
  return "";
}

export interface StartForm {
  password: string;
  startDate: string;
  hasTerms: boolean;
  hasAcceptedTerms: boolean;
}

// Start your plan: only what the details step did not ask (spec 048 Decision 5)
export function getStartError(form: StartForm): string {
  if (form.password.length < MINIMUM_PASSWORD_LENGTH) return `Choose a password of at least ${MINIMUM_PASSWORD_LENGTH} characters.`;
  if (!form.startDate) return "Choose the day of your first visit.";
  if (form.hasTerms && !form.hasAcceptedTerms) return "Please read and accept the terms and conditions.";
  return "";
}

// "Tuesday 8 December", the way the crew's day is said on every screen
// Built by hand: browsers disagree on en-ZA day padding
export function formatVisitDay(isoDate: string): string {
  const date = new Date(`${isoDate}T00:00:00`);
  const weekday = date.toLocaleDateString("en-GB", { weekday: "long" });
  const month = date.toLocaleDateString("en-GB", { month: "long" });
  return `${weekday} ${date.getDate()} ${month}`;
}

// The success screen's lines, from what the server made. Without a card the customer stays locked, with no visit (spec 064)
export function getSuccessLines(signUp: OfferSignUp, hasCard: boolean): string[] {
  const day = formatVisitDay(signUp.firstVisit);
  const visits = signUp.frequency === "Fortnightly" ? "every two weeks" : "every week";
  return [
    `Your ${signUp.packageName} plan starts on ${day}, then ${visits} on the same day.`,
    `Your first invoice is raised on ${day}. That day of the month is your billing day, and you can change it in the portal.`,
    hasCard ? "Your card pays it on the day. The card check comes off your first invoice." : "Save your card to open your portal. No visit is booked until you do.",
  ];
}
