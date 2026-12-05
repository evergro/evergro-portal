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
  // There is no list of quotes yet (spec 050), so a quote sits under Home
  return parent.startsWith("/portal") && parent !== "/portal/quotes" ? parent : "/portal";
}

// Back always goes to the logical parent (owner, 2026-12-03). Going back in history only when the entry before is that
// parent keeps the scroll place; anything else replaces this entry, so two screens never send Back to each other.
// A screen opened with ?return=<portal path> (the card check from a property) has that screen as its parent.
export function getBackTarget(
  path: string,
  previousPath: string | null | undefined,
  returnPath?: unknown,
): { useHistory: boolean; to: string } {
  const isPortalReturn = typeof returnPath === "string" && returnPath.startsWith("/portal");
  // Only the path: the query asks the screen to do something (?start=1 opens the plan), which Back must not repeat
  const to = isPortalReturn ? returnPath.split(/[?#]/)[0] : getParentPath(path);
  const previous = (previousPath ?? "").split(/[?#]/)[0].replace(/\/+$/, "");
  return { useHistory: previous === to.replace(/\/+$/, ""), to };
}
