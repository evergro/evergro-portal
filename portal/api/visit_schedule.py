import frappe
from frappe import _

from portal.services import sign_up_lock, visit_schedule


@frappe.whitelist(methods=["POST"])
def create_visits_now(subscription: str) -> list[str]:
	"""Staff only: the daily job for one subscription, now. Returns the visits it made."""
	frappe.only_for(("System Manager", "Accounts Manager"))
	doc = frappe.get_doc("Subscription", subscription)
	doc.check_permission("write")
	# The daily job passes these over in silence. Staff who press the button are told why nothing is made
	if doc.status == "Cancelled":
		frappe.throw(_("This plan is cancelled, so it gets no visits."), frappe.ValidationError)
	if sign_up_lock.is_sign_up_unpaid(doc.party):
		frappe.throw(_("No visits are made before the sign-up is paid."), frappe.ValidationError)
	return visit_schedule.create_visits_for_subscription(subscription)
