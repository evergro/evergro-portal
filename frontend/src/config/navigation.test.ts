import { describe, expect, it } from "vitest";
import router from "@/router";
import { getActiveTab, getParentPath } from "./navigation";

const staticRoutes = router.getRoutes().filter((route) => !route.path.includes("(") && !route.path.includes("?"));

describe("getActiveTab", () => {
  const expected: Record<string, string | null> = {
    "/portal": "/portal",
    "/portal/schedule": "/portal/schedule",
    "/portal/schedule/v1": "/portal/schedule",
    "/portal/support": "/portal/support",
    "/portal/account": "/portal/account",
    "/portal/account/payments/card": "/portal/account",
    "/portal/account/notifications/email": "/portal/account",
    "/portal/scheduled-things": null,
    "/promo": null,
    "/offer/spring-special/locate": null,
  };

  it.each(Object.entries(expected))("%s lights %s", (path, tab) => {
    expect(getActiveTab(path)).toBe(tab);
  });

  it("lights a tab for every portal route the router declares, by its first segment", () => {
    const portalRoutes = staticRoutes.filter((route) => route.path.startsWith("/portal"));
    expect(portalRoutes.length).toBeGreaterThan(15);
    for (const route of portalRoutes) {
      const path = route.path.replace(/:\w+/g, "x");
      const [, , segment] = path.split("/");
      expect(getActiveTab(path), path).toBe(segment ? `/portal/${segment}` : "/portal");
    }
  });

  it("lights no tab for the public offer routes", () => {
    for (const route of staticRoutes.filter((route) => /^\/(offer|promo|start)/.test(route.path))) {
      expect(getActiveTab(route.path), route.path).toBeNull();
    }
  });
});

describe("getParentPath", () => {
  it.each([
    ["/portal/account/payments/card", "/portal/account/payments"],
    ["/portal/schedule/v1", "/portal/schedule"],
    ["/portal/account", "/portal"],
    ["/portal", "/portal"],
    ["/portal/account/", "/portal"],
    ["/something/else", "/portal"],
  ])("%s goes up to %s", (path, parent) => {
    expect(getParentPath(path)).toBe(parent);
  });
});
