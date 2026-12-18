import frappe

from portal.services.properties import SERVICE

OTHER = "Other"


def execute():
	"""An Other address that is a garden becomes Service (spec 041): a subscription's Service Address, or a property the
	offer made for a CRM Lead. Billing and every other type stay. Safe twice: only Other addresses are read."""
	on_plans = frappe.get_all(
		"Subscription", filters={"custom_service_address": ["is", "set"]}, pluck="custom_service_address"
	)
	from_offer = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Address", "link_doctype": ["in", ["CRM Lead", "Lead"]]},
		pluck="parent",
	)
	gardens = set(on_plans) | set(from_offer)
	if not gardens:
		return
	for name in frappe.get_all(
		"Address", filters={"name": ["in", list(gardens)], "address_type": OTHER}, pluck="name"
	):
		frappe.db.set_value("Address", name, "address_type", SERVICE, update_modified=False)
