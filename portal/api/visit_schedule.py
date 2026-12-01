import frappe

from portal.services import visit_schedule


@frappe.whitelist(methods=["POST"])
def create_visits_now(subscription: str) -> list[str]:
	"""Staff only: the daily job for one subscription, now. Returns the visits it made."""
	frappe.only_for(("System Manager", "Accounts Manager"))
	frappe.get_doc("Subscription", subscription).check_permission("write")
	return visit_schedule.create_visits_for_subscription(subscription)
