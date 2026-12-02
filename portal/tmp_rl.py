import frappe
def run():
    for ip in ("127.0.0.1", "::1", "10.0.0.1"):
        frappe.cache.delete(frappe.cache.make_key(f"rl:portal.api.promo.submit_offer_request:{ip}"))
    print([k for k in frappe.cache.get_keys("rl:")][:10])
