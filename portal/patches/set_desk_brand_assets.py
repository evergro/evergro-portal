import frappe

APP_LOGO = "/assets/portal/images/Logo Landscape Black.png"
FAVICON = "/assets/portal/portal/favicon.svg"


def execute():
	"""The Desk shows the real Evergro wordmark and icon. A logo staff already chose is kept, so it is safe to run twice."""
	if not frappe.db.get_single_value("Navbar Settings", "app_logo"):
		frappe.db.set_single_value("Navbar Settings", "app_logo", APP_LOGO)
	if not frappe.db.get_single_value("Website Settings", "favicon"):
		frappe.db.set_single_value("Website Settings", "favicon", FAVICON)
