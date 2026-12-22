import frappe

from portal.services import visit_hold

# Customers are website users. Staff are system users, and their roles decide as usual.
# Hooks can only take permission away, never give more than the roles give.


def get_customers_for_user(user: str) -> list[str]:
	return frappe.get_all("Portal User", filters={"user": user, "parenttype": "Customer"}, pluck="parent")


def is_customer_user(user: str) -> bool:
	return frappe.db.get_value("User", user, "user_type") == "Website User"


def has_service_visit_permission(doc, ptype=None, user=None, debug=False):
	user = user or frappe.session.user
	if user == "Administrator" or not is_customer_user(user):
		return None
	# A customer reads their own visits, which also lets Frappe serve that visit's private photos to them
	return ptype in ("read", "select", "print") and doc.customer in get_customers_for_user(user)


def get_service_visit_conditions(user=None):
	user = user or frappe.session.user
	if user == "Administrator" or not is_customer_user(user):
		# Staff and crew do not see the held visits as stops (spec 069)
		return visit_hold.get_list_condition()
	customers = get_customers_for_user(user)
	if not customers:
		return "1=0"
	names = ", ".join(frappe.db.escape(customer) for customer in customers)
	return f"`tabService Visit`.`customer` in ({names})"
