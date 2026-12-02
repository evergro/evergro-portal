import { reactive, watch } from "vue"
import type { MeasureShape } from "@/types"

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
  addOns: string[]
  details: { name: string; email: string; phone: string; birthday: string }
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
  addOns: [],
  details: { name: "", email: "", phone: "", birthday: "" },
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
    const campaign = state.campaign
    Object.assign(state, blank(), { campaign })
  }
  return { state, reset }
}
