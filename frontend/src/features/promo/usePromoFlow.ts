import { reactive, watch } from "vue"
import type { MeasureShape, OfferSignUp, PaymentChoiceId } from "@/types"

interface PromoState {
  campaign: string
  street: string
  suburb: string
  city: string
  postalCode: string
  answers: Record<string, string>
  shapes: MeasureShape[]
  pin: { lat: number; lng: number } | null
  packageId: string
  // "Weekly" when the visitor chose Every week instead on the plan; empty: the answers decide (spec 026)
  frequency: "" | "Weekly"
  addOns: string[]
  // The pin is outside every Route Zone: no plan, and the waitlist after the details (spec 027). Checked on the server
  isWaitlisted: boolean
  // What the waitlist screen names, from the server's answer
  waitlistSuburb: string
  details: { name: string; email: string; phone: string; birthday: string }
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
  shapes: [],
  pin: null,
  packageId: "",
  frequency: "",
  addOns: [],
  isWaitlisted: false,
  waitlistSuburb: "",
  details: { name: "", email: "", phone: "", birthday: "" },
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

// One progress bar for the whole journey from the address on. A stage plus how far through it (0 to 1) gives a position
// between 0 and 1, so the bar keeps moving smoothly from step to step and inside the list of questions.
const STAGES = ["address", "questions", "measure", "plan", "details", "done"] as const
export type Stage = (typeof STAGES)[number]
export const getJourneyProgress = (stage: Stage, fraction = 0): number => (STAGES.indexOf(stage) + fraction) / (STAGES.length - 1)

// A pin outside our zones skips the plan, because no price is shown (spec 027 Decision 1)
export const getStepAfterMeasure = (isServed: boolean): string => (isServed ? "plan" : "details");
export const getStepBeforeDetails = (isWaitlisted: boolean): string => (isWaitlisted ? "measure" : "plan");
