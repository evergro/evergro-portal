import frappe

from portal.services.profile import get_first_name


def get_home(customer: str) -> dict:
	"""Everything Home shows, in one request. The greeting names the person (the User), not the customer."""
	user = frappe.db.get_value("User", frappe.session.user, ["first_name", "full_name"], as_dict=True)
	return {
		"firstName": get_first_name(user),
		"nextVisit": None,
		"lastVisit": None,
	}
