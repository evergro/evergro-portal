import frappe

PORTAL_PATH = "/portal"


def get_dashboard_url(user: str) -> str:
	if frappe.db.get_value("User", user, "user_type") == "Website User":
		return PORTAL_PATH
	return "/app"


def set_portal_redirect(user, method=None) -> None:
	"""A customer who sets their password lands in the portal. Frappe sends a Website User to the redirect URL of the User, if it has one.
	Staff are System Users, so they still go to Desk."""
	if user.user_type != "Website User" or user.redirect_url:
		return
	if any(row.role == "Customer" for row in user.roles):
		user.redirect_url = PORTAL_PATH
