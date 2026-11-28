import { beforeEach, describe, expect, it, vi } from "vitest";
import { handleRequestError, isNotLinkedToCustomer } from "./session";

describe("handleRequestError", () => {
  beforeEach(() => {
    isNotLinkedToCustomer.value = false;
    vi.stubGlobal("location", { pathname: "/portal/schedule", search: "", href: "" });
  });

  it("sends a 403 to login and back to the same page", () => {
    handleRequestError({ response: { status: 403 } });
    expect(window.location.href).toBe("/login?redirect-to=%2Fportal%2Fschedule");
  });

  it("sends a 401 to login", () => {
    handleRequestError({ response: { status: 401 } });
    expect(window.location.href).toContain("/login?redirect-to=");
  });

  it("shows the not linked message and does not go to login, so there is no loop", () => {
    handleRequestError({ exc_type: "NotLinkedToCustomer", response: { status: 403 } });
    expect(isNotLinkedToCustomer.value).toBe(true);
    expect(window.location.href).toBe("");
  });

  it("ignores other errors", () => {
    handleRequestError({ response: { status: 500 } });
    expect(window.location.href).toBe("");
    expect(isNotLinkedToCustomer.value).toBe(false);
  });
});
