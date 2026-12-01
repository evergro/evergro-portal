import frappe

PORTAL_PATH = "/portal"

# Roles another app gives every new User. Wiki's `after_insert` adds Wiki User, which has desk access, so the next save made a customer a System User and sent them to `/apps` (spec 017, Decision 16).
ROLES_ADDED_TO_EVERY_USER = ("Wiki User",)


def get_dashboard_url(user: str) -> str:
	if frappe.db.get_value("User", user, "user_type") == "Website User":
		return PORTAL_PATH
	return "/app"


def validate_user(user, method=None) -> None:
	keep_customer_a_website_user(user)
	set_portal_redirect(user)


def keep_customer_a_website_user(user) -> None:
	"""A customer whose only desk roles came from another app keeps no desk role and stays a Website User."""
	roles = [row.role for row in user.roles]
	if "Customer" not in roles:
		return
	added_roles = [role for role in roles if role in ROLES_ADDED_TO_EVERY_USER]
	if not added_roles or has_desk_role_besides(roles, added_roles):
		return
	user.roles = [row for row in user.roles if row.role not in added_roles]
	user.user_type = "Website User"


def has_desk_role_besides(roles: list[str], ignored_roles: list[str]) -> bool:
	other_roles = [role for role in roles if role not in ignored_roles]
	if not other_roles:
		return False
	return bool(frappe.get_all("Role", filters={"name": ("in", other_roles), "desk_access": 1}, limit=1))


def set_portal_redirect(user, method=None) -> None:
	"""A customer who sets their password lands in the portal. Frappe sends a Website User to the redirect URL of the User, if it has one.
	Staff are System Users, so they still go to Desk."""
	if user.user_type != "Website User" or user.redirect_url:
		return
	if any(row.role == "Customer" for row in user.roles):
		user.redirect_url = PORTAL_PATH
