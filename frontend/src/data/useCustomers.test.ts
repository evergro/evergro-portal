import { setConfig } from "frappe-ui";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { CustomerAccount } from "@/types";

const accounts: CustomerAccount[] = [
  { id: "Business Account", name: "Business Account", isActive: true },
  { id: "Personal Account", name: "Personal Account", isActive: false },
];

describe("useCustomers", () => {
  beforeEach(() => {
    vi.resetModules();
    sessionStorage.clear();
  });

  it("reads the customer list with GET and shares one resource", async () => {
    const fetcher = vi.fn().mockResolvedValue(accounts);
    setConfig("resourceFetcher", fetcher);
    const { useCustomers } = await import("./useCustomers");

    const first = useCustomers();
    const second = useCustomers();
    await vi.waitFor(() => expect(first.data).toEqual(accounts));

    expect(second).toBe(first);
    expect(fetcher).toHaveBeenCalledOnce();
    expect(fetcher.mock.calls[0][0]).toMatchObject({ url: "portal.api.portal.get_customers", method: "GET" });
  });

  it("switches by showing the loading screen, asking the server and then reloading the page", async () => {
    const call = vi.fn().mockResolvedValue({ status: "ok" });
    const reload = vi.fn();
    vi.doMock("frappe-ui", async (importOriginal) => ({ ...(await importOriginal<object>()), call }));
    vi.stubGlobal("location", { reload });
    const { switchCustomer } = await import("./useCustomers");

    await switchCustomer("Personal Account", "Personal Account");

    expect(call).toHaveBeenCalledWith("portal.api.portal.switch_customer", { customer: "Personal Account" });
    expect(reload).toHaveBeenCalledOnce();
    expect(sessionStorage.getItem("portal.switchingTo")).toBe("Personal Account");
  });

  it("locks an unpaid sign-up out of every portal page except the ones that pay", async () => {
    const { isLockedOut } = await import("./useCustomers");
    const unpaid = [{ ...accounts[0], isSignUpUnpaid: true }];

    expect(isLockedOut(unpaid, "/portal")).toBe(true);
    expect(isLockedOut(unpaid, "/portal/schedule")).toBe(true);
    expect(isLockedOut(unpaid, "/portal/finish-sign-up")).toBe(false);
    expect(isLockedOut(unpaid, "/portal/account/payments/card")).toBe(false);
    expect(isLockedOut(unpaid, "/offer/spring")).toBe(false);
    expect(isLockedOut(accounts, "/portal")).toBe(false);
    expect(isLockedOut(undefined, "/portal")).toBe(false);
  });
});
