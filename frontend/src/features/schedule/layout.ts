import { onBeforeUnmount, ref } from "vue";

// The width (Tailwind `lg`) from which Schedule shows the visit beside the list instead of full screen
export const WIDE_SCREEN_QUERY = "(min-width: 1024px)";

export const isWideScreen = () => window.matchMedia(WIDE_SCREEN_QUERY).matches;

// The same as a ref that follows the window size, for what CSS alone cannot decide
export function useWideScreen() {
  const query = window.matchMedia(WIDE_SCREEN_QUERY);
  const isWide = ref(query.matches);
  const update = (event: MediaQueryListEvent) => (isWide.value = event.matches);
  query.addEventListener("change", update);
  onBeforeUnmount(() => query.removeEventListener("change", update));
  return isWide;
}
