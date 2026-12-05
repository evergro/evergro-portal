import { onBeforeUnmount, ref } from "vue";

// Below Tailwind's `md`: the offer landing and the questions read as a full-screen story on a phone (spec 049
// Decisions 15 and 16). One layout is rendered, not both, so every test id stays unique.
export const PHONE_QUERY = "(max-width: 767.98px)";

export function usePhoneScreen() {
  const query = window.matchMedia(PHONE_QUERY);
  const isPhone = ref(query.matches);
  const update = (event: MediaQueryListEvent) => (isPhone.value = event.matches);
  query.addEventListener("change", update);
  onBeforeUnmount(() => query.removeEventListener("change", update));
  return isPhone;
}

// The footer line under the story's button: the reward, the notice, the end date. Never "cancel any time": a plan
// is cancelled with 4 weeks' notice (spec 049 Decision 15).
export function getStoryFooter(rewardLabel: string | null | undefined, endsOnText: string | null): string[] {
  return [rewardLabel, "4 weeks' notice", endsOnText].filter((part): part is string => !!part);
}
