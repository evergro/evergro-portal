import frappe

from portal.services import notifications


def execute():
	"""Email and WhatsApp switches with the defaults for every customer that has none saved (spec 041). The senders
	answer the same as before, because no row already meant the defaults. Safe twice."""
	for customer in frappe.get_all("Customer", pluck="name"):
		notifications.save_defaults(customer)
