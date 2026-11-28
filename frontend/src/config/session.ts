export function goToLogin() {
  const path = window.location.pathname + window.location.search;
  window.location.href = `/login?redirect-to=${encodeURIComponent(path)}`;
}
