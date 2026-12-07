import { reactive, watch } from "vue"
import type { MeasureShape, OfferSignUp, PaymentChoiceId } from "@/types"

interface PromoState {
  campaign: string
  street: string
  suburb: string
  city: string
  postalCode: string
  answers: Record<string, string>
  // How many questions this campaign asks, for the progress bar; null until they have loaded (spec 052)
  questionCount: number | null
  shapes: MeasureShape[]
  pin: { lat: number; lng: number } | null
  packageId: string
  // Weekly or Fortnightly when the visitor chose it with the switch on the plan; empty: the answers decide (specs 026, 060)
  frequency: "" | "Weekly" | "Fortnightly"
  addOns: string[]
  // The pin is outside every Route Zone: no plan, and the waitlist after the details (spec 027). Checked on the server
  isWaitlisted: boolean
  // What the waitlist screen names, from the server's answer
  waitlistSuburb: string
  details: { name: string; email: string; phone: string }
  // The contact box on the details step (spec 048 Decision 7); every request sends consent only when it is ticked
  consent: boolean
  // The how-to card on the measure map was closed (spec 048 Decision 12)
  isMapHelpClosed: boolean
  // The plan was priced and the chosen package has a price, so the details step signs the visitor up (spec 029)
  isPriced: boolean
  startDate: string
  payment: PaymentChoiceId
  // What the server made at sign-up, for the success screen after the card page
  signUp: OfferSignUp | null
  // The referral code of the link the friend opened (spec 032), sent with the sign-up or request
  ref: string
}

const KEY = "evergro-offer-flow"
const blank = (): PromoState => ({
  campaign: "",
  street: "",
  suburb: "",
  city: "",
  postalCode: "",
  answers: {},
  questionCount: null,
  shapes: [],
  pin: null,
  packageId: "",
  frequency: "",
  addOns: [],
  isWaitlisted: false,
  waitlistSuburb: "",
  details: { name: "", email: "", phone: "" },
  consent: false,
  isMapHelpClosed: false,
  isPriced: false,
  startDate: "",
  payment: "service_day",
  signUp: null,
  ref: "",
})

function load(): PromoState {
  try {
    const saved = sessionStorage.getItem(KEY)
    return saved ? { ...blank(), ...JSON.parse(saved) } : blank()
  } catch {
    return blank()
  }
}

// Module-level so every step of the offer shares one state.
const state = reactive<PromoState>(load())
watch(state, (value) => sessionStorage.setItem(KEY, JSON.stringify(value)), { deep: true })

// A step of the offer flow, under the campaign the visitor came from. The address of an offer is a long random
// token (spec 025), so there is no default campaign: without one the visitor goes to the start page.
export const offerStep = (step = ""): string => {
  if (!state.campaign) return "/"
  return step ? `/offer/${state.campaign}/${step}` : `/offer/${state.campaign}`
}

export function usePromoFlow() {
  function reset() {
    const { campaign, ref } = state
    Object.assign(state, blank(), { campaign, ref })
  }
  return { state, reset }
}

// The progress bar counts only the steps before the price (spec 052): the address, each of the campaign's questions
// (the one screen that says so when it has none), the drawing and the details. Every step is the same length, and the
// last one is nearly full. The price page and what follows have no bar.
export type JourneyStep = "address" | "questions" | "measure" | "details"
export function getJourneyProgress(step: JourneyStep, questionCount: number | null, questionsDone = 0): number {
  // Until the campaign's questions have loaded there is nothing true to show
  if (questionCount == null) return 0
  const screens = Math.max(questionCount, 1)
  const position = { address: 0, questions: 1 + questionsDone, measure: screens + 1, details: screens + 2 }[step]
  return (position + 1) / (screens + 4)
}

// The details step is done: the plan and Start your plan send a visitor without them back to it
export const hasContactDetails = (value: Pick<PromoState, "details" | "consent">): boolean =>
  !!value.details.name.trim() && !!value.details.phone.trim() && !!value.details.email.trim() && value.consent

// What the waitlist request, the quote request and the sign-up send (spec 025, 027, 029). The server works every
// amount out again from the selection.
export function getOfferRequest(value: PromoState, slug: string, termsVersion: string | null, isSignUp: boolean) {
  const isWaitlist = value.isWaitlisted
  return {
    slug,
    details: JSON.stringify({ ...value.details, address: value.street, suburb: value.suburb, city: value.city, postal_code: value.postalCode, consent: value.consent ? 1 : 0 }),
    selection: JSON.stringify({
      answers: value.answers,
      shapes: value.shapes,
      pin: value.pin,
      package: isWaitlist ? null : value.packageId,
      frequency: value.frequency || null,
      add_ons: isWaitlist ? [] : value.addOns,
      terms_version: termsVersion,
      start_date: isSignUp ? value.startDate : null,
      payment: isSignUp ? value.payment : null,
      ref: value.ref || null,
    }),
  }
}
