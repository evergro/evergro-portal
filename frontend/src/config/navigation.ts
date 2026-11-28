export const tabs = [
  { label: "Home", to: "/portal", icon: "home" },
  { label: "Schedule", to: "/portal/schedule", icon: "calendar" },
  { label: "Support", to: "/portal/support", icon: "message" },
  { label: "Account", to: "/portal/account", icon: "user" },
] as const;

// The active tab comes from the route, so /portal/schedule/<id> keeps Schedule lit. Home matches only itself.
export function getActiveTab(path: string): string | null {
  const [home, ...others] = tabs;
  const match = others.find((tab) => path === tab.to || path.startsWith(`${tab.to}/`));
  if (match) return match.to;
  return path === home.to ? home.to : null;
}

// Where Back goes on a screen that was opened directly: one level up, never above Home
export function getParentPath(path: string): string {
  const parent = path.replace(/\/+$/, "").split("/").slice(0, -1).join("/");
  return parent.startsWith("/portal") ? parent : "/portal";
}
