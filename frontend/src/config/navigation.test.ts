import { describe, expect, it } from "vitest";
import router from "@/router";
import { getActiveTab, getBackTarget, getParentPath } from "./navigation";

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
    // The bell's list (spec 044), a quote (spec 050) and the Finish your sign-up screen (spec 064) belong to no tab
    const portalRoutes = staticRoutes.filter((route) => route.path.startsWith("/portal") && route.path !== "/portal/notifications" && route.path !== "/portal/finish-sign-up" && !route.path.startsWith("/portal/quotes"));
    expect(portalRoutes.length).toBeGreaterThan(15);
    expect(getActiveTab("/portal/notifications")).toBeNull();
    expect(getActiveTab("/portal/quotes/x")).toBeNull();
    expect(getParentPath("/portal/quotes/x")).toBe("/portal");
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

describe("getBackTarget", () => {
  it("goes back in history when the screen before is the parent", () => {
    expect(getBackTarget("/portal/account/payments/card", "/portal/account/payments")).toEqual({ useHistory: true, to: "/portal/account/payments" });
  });

  it("replaces with the parent when the screen before is a sibling, so Back never loops", () => {
    expect(getBackTarget("/portal/account/payments", "/portal/account/payments/card")).toEqual({ useHistory: false, to: "/portal/account" });
    expect(getBackTarget("/portal/account/payments/card", "/portal/account/payments/transactions")).toEqual({ useHistory: false, to: "/portal/account/payments" });
  });

  it("replaces with the parent on a screen opened directly", () => {
    expect(getBackTarget("/portal/account/properties/ADDR-1", null)).toEqual({ useHistory: false, to: "/portal/account/properties" });
  });

  it("ignores a query on the screen before", () => {
    expect(getBackTarget("/portal/schedule/v1", "/portal/schedule?view=list").useHistory).toBe(true);
  });

  it("takes a portal return path as the parent, and ignores any other", () => {
    expect(getBackTarget("/portal/account/payments/card", null, "/portal/account/properties/A1?start=1")).toEqual({ useHistory: false, to: "/portal/account/properties/A1" });
    expect(getBackTarget("/portal/account/payments/card", "/portal/account/properties/A1", "/portal/account/properties/A1?start=1").useHistory).toBe(true);
    expect(getBackTarget("/portal/account/payments/card", null, "https://example.com").to).toBe("/portal/account/payments");
  });
});
