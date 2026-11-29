import { describe, expect, it } from "vitest";
import { isSouthAfricanMobile } from "./phone";

describe("isSouthAfricanMobile", () => {
  it.each(["0825550188", "082 555 0188", "+27 82 555 0188", "27825550188", "(082) 555-0188", "0615550188", "0725550188"])(
    "accepts %s",
    (text) => expect(isSouthAfricanMobile(text)).toBe(true),
  );

  it.each(["", "12345", "0115550188", "08255501889", "082555018", "+44 7700 900123", "phone me"])(
    "refuses %s",
    (text) => expect(isSouthAfricanMobile(text)).toBe(false),
  );
});
