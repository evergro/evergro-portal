import { describe, expect, it } from "vitest";
import { getPhoneLink, getWhatsappLink } from "./useSupport";

describe("support links", () => {
  it("takes the spaces out of the phone number", () => {
    expect(getPhoneLink("082 925 4447")).toBe("tel:0829254447");
  });

  it("builds the WhatsApp link from the digits", () => {
    expect(getWhatsappLink("27829254447")).toBe("https://wa.me/27829254447");
  });
});
