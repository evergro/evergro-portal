"""Visits are held while frappe_paystack's Service Paused tag is on the customer (spec 069).

"On hold" is derived from the tag and the switch, never copied onto a visit. The one stored fact is a Comment on a
visit whose day passed during a hold: the tag is gone once they pay, and the visit must not look missed."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate, nowdate
from frappe_paystack.utils import service_pause

SETTINGS = "Evergro Portal Settings"
SWITCH = "hold_visits_when_overdue"
VISIT = "Service Visit"
MARK_SUBJECT = "Visit on hold"
ACTIVE = "active"
PASSED = "passed"


class VisitOnHold(frappe.ValidationError):
	pass


def is_enabled() -> bool:
	# Read from the stored values, so a site that has not migrated the field yet reads as off
	return bool(cint(frappe.db.get_singles_dict(SETTINGS).get(SWITCH)))


def is_held(customer: str) -> bool:
	return is_enabled() and service_pause.is_service_paused(customer)


def get_held_customers() -> set[str]:
	return service_pause.get_paused_customers() if is_enabled() else set()


def get_hold(visit) -> str | None:
	"""`active` while the customer is held, `passed` for a day that went by during an earlier hold, else None. A visit
	with an arrival was worked, so it is not on hold, and a day from before the hold is not either (spec 072)."""
	if visit.status != "Upcoming" or visit.arrival_time:
		return None
	if is_held(visit.customer) and not is_from_before_the_hold(visit):
		return ACTIVE
	return PASSED if is_marked(visit.name) else None


def is_from_before_the_hold(visit) -> bool:
	day = getdate(visit.scheduled_date)
	if day >= getdate() or is_marked(visit.name):
		return False
	since = get_held_since(visit.customer)
	return bool(since and day < since)


def get_hold_fields(visit) -> dict:
	"""Laid over a visit for the portal. A held visit cannot be skipped or moved."""
	hold = get_hold(visit)
	if not hold:
		return {"hold": None}
	return {"hold": hold, "canSkip": False, "canReschedule": False, "rescheduleDates": []}


def assert_not_held(visit: str) -> None:
	if get_hold(frappe.get_doc(VISIT, visit)):
		frappe.throw(_("This visit is on hold, so it cannot be changed."), VisitOnHold)


def get_list_condition() -> str:
	"""Leaves held visits of today and later off the staff and crew lists. Past ones stay, for staff to decide."""
	customers = get_held_customers()
	if not customers:
		return ""
	names = ", ".join(frappe.db.escape(customer) for customer in sorted(customers))
	return (
		f"not (`tabService Visit`.`status` = 'Upcoming' and `tabService Visit`.`customer` in ({names})"
		f" and `tabService Visit`.`scheduled_date` >= {frappe.db.escape(nowdate())})"
	)


def get_held_since(customer: str):
	tagged = frappe.db.get_value(
		"Tag Link",
		{
			"document_type": "Customer",
			"document_name": customer,
			"tag": service_pause.SERVICE_PAUSED_TAG,
		},
		"creation",
	)
	return getdate(tagged) if tagged else None


def is_marked(visit: str) -> bool:
	filters = {"reference_doctype": VISIT, "reference_name": visit, "subject": MARK_SUBJECT}
	return bool(frappe.db.exists("Comment", filters))


def mark_passed(customer: str, last_day) -> None:
	"""Marks the Upcoming visits dated from the start of the hold to `last_day`. Safe to run twice."""
	since = get_held_since(customer)
	if not since or since > getdate(last_day):
		return
	filters = {
		"customer": customer,
		"status": "Upcoming",
		"scheduled_date": ["between", [since, last_day]],
	}
	visits = frappe.get_all(
		VISIT, filters=filters, fields=["name", "arrival_time"], order_by="scheduled_date asc"
	)
	for visit in visits:
		# The crew came, so the day was not lost to the hold (spec 072)
		if not visit.arrival_time and not is_marked(visit.name):
			add_mark(visit.name)


def add_mark(visit: str) -> None:
	frappe.get_doc(
		{
			"doctype": "Comment",
			"comment_type": "Info",
			"reference_doctype": VISIT,
			"reference_name": visit,
			"subject": MARK_SUBJECT,
			"content": _("On hold: an invoice was overdue on the visit day. Staff decide what happens next."),
		}
	).insert(ignore_permissions=True)


def record_passed_holds() -> None:
	"""Cron at 23:55, when the day's visits can no longer be worked."""
	for customer in sorted(get_held_customers()):
		mark_passed(customer, nowdate())


def release_after_payment(payment, method=None) -> None:
	"""Payment Entry on_submit. Queued, so nothing here can fail a payment."""
	if not is_enabled() or payment.payment_type != "Receive" or payment.party_type != "Customer":
		return
	if not any(row.reference_doctype == "Sales Invoice" for row in payment.references):
		return
	if service_pause.is_service_paused(payment.party):
		frappe.enqueue(
			"portal.services.visit_hold.release",
			queue="short",
			enqueue_after_commit=True,
			customer=payment.party,
		)


def release(customer: str) -> None:
	"""Ends the pause at once when frappe_paystack's own rule no longer names the customer."""
	should_pause = service_pause.get_customers_to_pause()
	if should_pause is None or customer in should_pause or not service_pause.is_service_paused(customer):
		return
	# Today's visit can still be worked, so only earlier days are recorded
	mark_passed(customer, add_days(nowdate(), -1))
	user = frappe.session.user
	try:
		# Removing a tag needs write on Customer, which a payment's own user may not have
		frappe.set_user("Administrator")
		service_pause.set_pause(customer, False)
	finally:
		frappe.set_user(user)
