import frappe
from erpnext.controllers.website_list_for_contact import get_parents_for_user
from frappe import _


def get_customer_for_session() -> str:
	if frappe.session.user == "Guest":
		frappe.throw(_("Please log in."), frappe.PermissionError)

	customers = get_parents_for_user("Customer")
	if len(customers) != 1:
		frappe.throw(_("Your login is not linked to one customer account."), frappe.PermissionError)
	return customers[0]


def assert_owns(doctype: str, name: str, customer: str, customer_field: str = "customer") -> None:
	# A record that is not theirs looks the same as one that does not exist, so ids cannot be guessed.
	if not name or frappe.db.get_value(doctype, name, customer_field) != customer:
		frappe.throw(_("Not found"), frappe.DoesNotExistError)
