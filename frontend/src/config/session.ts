import { call } from "frappe-ui";
import { ref } from "vue";

// Set when the login works but belongs to no customer. The shell then shows a clear message, not a login loop.
export const isNotLinkedToCustomer = ref(false);

export function goToLogin() {
  const path = window.location.pathname + window.location.search;
  window.location.href = `/login?redirect-to=${encodeURIComponent(path)}`;
}

export async function logout() {
  await call("logout");
  window.location.href = "/";
}

// A 401 or 403 means the session ended, except when the server says the login has no customer:
// the login page would send that person straight back, so they would loop.
export function handleRequestError(error: any) {
  if (error?.exc_type === "NotLinkedToCustomer") {
    isNotLinkedToCustomer.value = true;
    return;
  }
  if ([401, 403].includes(error?.response?.status)) goToLogin();
}
