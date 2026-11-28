import { ref, watch } from "vue";
import { useCustomers } from "./useCustomers";
import { useProfile } from "./useProfile";

const STORAGE_KEY = "portal.switchingTo";
const MINIMUM_VISIBLE_MS = 500;

// The name is kept in sessionStorage so the loading screen stays up across the page reload that a switch causes
const switchingTo = ref<string | null>(sessionStorage.getItem(STORAGE_KEY));

export function startSwitching(customerName: string) {
  sessionStorage.setItem(STORAGE_KEY, customerName);
  switchingTo.value = customerName;
}

function finishSwitching() {
  sessionStorage.removeItem(STORAGE_KEY);
  switchingTo.value = null;
}

// The loading screen goes away once the data of the new customer is on the screen
export function useSwitching() {
  const profile = useProfile();
  const customers = useCustomers();
  const shownAt = Date.now();

  watch(
    () => [profile.data, profile.error, customers.data, customers.error],
    () => {
      if (!switchingTo.value) return;
      const hasFailed = Boolean(profile.error || customers.error);
      if (!hasFailed && !(profile.data && customers.data)) return;
      setTimeout(finishSwitching, Math.max(0, MINIMUM_VISIBLE_MS - (Date.now() - shownAt)));
    },
    { immediate: true },
  );

  return { switchingTo };
}
