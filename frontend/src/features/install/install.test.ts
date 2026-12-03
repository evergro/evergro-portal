import { describe, expect, it } from "vitest";
import { getInstallPlatform, isInstallShown } from "./install";

const IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Version/17.0 Mobile/15E148 Safari/604.1";
const ANDROID = "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36";
const DESKTOP = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36";

describe("getInstallPlatform", () => {
  it("knows an iPhone and an Android phone", () => {
    expect(getInstallPlatform(IPHONE, false)).toBe("iphone");
    expect(getInstallPlatform(ANDROID, false)).toBe("android");
  });

  it("asks nothing on a computer or when already installed", () => {
    expect(getInstallPlatform(DESKTOP, false)).toBeNull();
    expect(getInstallPlatform(IPHONE, true)).toBeNull();
    expect(getInstallPlatform(ANDROID, true)).toBeNull();
  });
});

describe("isInstallShown", () => {
  it("never shows on the first open", () => {
    expect(isInstallShown("iphone", 1, false)).toBe(false);
    expect(isInstallShown("iphone", 2, false)).toBe(true);
  });

  it("stays away once dismissed or without a phone", () => {
    expect(isInstallShown("android", 5, true)).toBe(false);
    expect(isInstallShown(null, 5, false)).toBe(false);
  });
});
