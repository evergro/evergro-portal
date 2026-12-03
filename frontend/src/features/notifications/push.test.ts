import { describe, expect, it } from "vitest";
import { getKeyBytes, getPushBlock, isPushPromptShown, type PushEnvironment } from "./push";

const android: PushEnvironment = { userAgent: "Mozilla/5.0 (Linux; Android 14)", isStandalone: true, isSupported: true, permission: "default" };
const iphone = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X)";

describe("push on this device", () => {
  it("asks on Home only in the installed app, before the browser was asked, until dismissed", () => {
    expect(isPushPromptShown(android, false)).toBe(true);
    expect(isPushPromptShown({ ...android, isStandalone: false }, false)).toBe(false);
    expect(isPushPromptShown({ ...android, permission: "granted" }, false)).toBe(false);
    expect(isPushPromptShown({ ...android, permission: "denied" }, false)).toBe(false);
    expect(isPushPromptShown(android, true)).toBe(false);
  });

  it("explains that an iPhone needs the home-screen app", () => {
    expect(getPushBlock({ ...android, userAgent: iphone, isStandalone: false })).toBe("iphone-tab");
    expect(getPushBlock({ ...android, userAgent: iphone, isStandalone: true })).toBeNull();
  });

  it("says when the browser cannot or will not", () => {
    expect(getPushBlock({ ...android, isSupported: false, permission: "unsupported" })).toBe("unsupported");
    expect(getPushBlock({ ...android, permission: "denied" })).toBe("denied");
    expect(getPushBlock(android)).toBeNull();
  });

  it("turns the server's key into the bytes the browser wants", () => {
    expect(Array.from(getKeyBytes("AQID_w"))).toEqual([1, 2, 3, 255]);
  });
});
