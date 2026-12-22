"""The Google review ask (spec 039, spec 061 brief item 13).

One button to Evergro's Google review page, added to the receipt email and the visit-done message. It goes only to a
customer who allows promotions on that channel, never after a failed or late payment, and once per customer for each
`REVIEW_ASK_DAYS`. Every send of one event (the email and the WhatsApp of one visit) shares one ask, and the ask is
written down as an Info Comment on the Customer, so the setting has one owner and no new doctype."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate, nowdate

from portal.services import message_blocks, notifications
from portal.services.customer_notifications import get_customer_users
from portal.services.visits import get_review_url

SETTINGS = "Evergro Portal Settings"
MARKER = "Review ask: "
# One ask in this many days for each customer (spec 061, 2026-12-18)
REVIEW_ASK_DAYS = 90


def get_ask_days() -> int:
	return REVIEW_ASK_DAYS


def get_customer_of(user_or_customer: str) -> str | None:
	if frappe.db.exists("Customer", user_or_customer):
		return user_or_customer
	return frappe.db.get_value("Portal User", {"parenttype": "Customer", "user": user_or_customer}, "parent")


def has_late_or_failed_payment(customer: str, payment=None) -> bool:
	"""An overdue invoice, a payment that failed since the last good one, or (for a receipt) a late payment."""
	if frappe.db.exists(
		"Sales Invoice",
		{"customer": customer, "docstatus": 1, "outstanding_amount": [">", 0], "due_date": ["<", nowdate()]},
	):
		return True
	if has_failed_since_last_payment(customer):
		return True
	return bool(payment and is_payment_late(payment))


def has_failed_since_last_payment(customer: str) -> bool:
	users = get_customer_users(customer)
	failed = frappe.get_all(
		"Notification Log",
		filters={"type": "Payment Failed", "for_user": ["in", users or [""]]},
		pluck="creation",
		order_by="creation desc",
		limit=1,
	)
	if not failed:
		return False
	paid = frappe.get_all(
		"Payment Entry",
		filters={"party_type": "Customer", "party": customer, "docstatus": 1},
		pluck="creation",
		order_by="creation desc",
		limit=1,
	)
	return not paid or failed[0] > paid[0]


def is_payment_late(payment_name: str) -> bool:
	payment = frappe.db.get_value("Payment Entry", payment_name, ["posting_date"], as_dict=True)
	if not payment:
		return False
	for row in frappe.get_all(
		"Payment Entry Reference",
		filters={"parent": payment_name, "reference_doctype": "Sales Invoice"},
		pluck="reference_name",
	):
		due_date = frappe.db.get_value("Sales Invoice", row, "due_date")
		if due_date and getdate(payment.posting_date) > getdate(due_date):
			return True
	return False


def get_marker(document: tuple[str, str]) -> str:
	return f"{MARKER}{document[0]} {document[1]}"


def was_asked_for(customer: str, document: tuple[str, str]) -> bool:
	return bool(
		frappe.db.exists(
			"Comment",
			{
				"comment_type": "Info",
				"reference_doctype": "Customer",
				"reference_name": customer,
				"content": get_marker(document),
			},
		)
	)


def was_asked_recently(customer: str) -> bool:
	since = add_days(nowdate(), -get_ask_days())
	return bool(
		frappe.db.exists(
			"Comment",
			{
				"comment_type": "Info",
				"reference_doctype": "Customer",
				"reference_name": customer,
				"content": ["like", f"{MARKER}%"],
				"creation": [">", since],
			},
		)
	)


def record_ask(customer: str, document: tuple[str, str]) -> None:
	frappe.get_doc(
		{
			"doctype": "Comment",
			"comment_type": "Info",
			"reference_doctype": "Customer",
			"reference_name": customer,
			"content": get_marker(document),
		}
	).insert(ignore_permissions=True)


def get_review_link(
	customer_or_user: str, channel: str, document: tuple[str, str], payment: str | None = None
) -> str | None:
	"""The Google review link to add to this message, or None. Records the ask the first time it says yes for
	`document`, so the same event's other channel still gets it and the next 90 days do not."""
	customer = get_customer_of(customer_or_user)
	url = get_review_url()
	if not (customer and url and get_ask_days()):
		return None
	if not notifications.is_message_allowed(customer, channel, "promotions"):
		return None
	if has_late_or_failed_payment(customer, payment):
		return None
	if not was_asked_for(customer, document):
		if was_asked_recently(customer):
			return None
		record_ask(customer, document)
	return url


def get_review_ask(
	customer_or_user: str, document_type: str, document_name: str, payment: str | None = None
) -> str:
	"""For an email body: the button, or nothing. `{{ get_review_ask(customer, "Payment Entry", doc.name, doc.name) }}`
	in the receipt, `{{ get_review_ask(doc.for_user, doc.document_type, doc.document_name) }}` in the visit-done email."""
	url = get_review_link(customer_or_user, "Email", (document_type, document_name), payment)
	if not url:
		return ""
	return message_blocks.get_button(_("Rate us on Google"), url)


def get_review_panel(customer_or_user: str, document_type: str, document_name: str) -> str:
	"""For the visit-done email: a panel asking for a review, or nothing when we may not ask."""
	url = get_review_link(customer_or_user, "Email", (document_type, document_name))
	if not url:
		return ""
	return message_blocks.get_panel(
		_("Happy with the work?"),
		_("A short Google review helps other people near you find us."),
		_("Rate us on Google"),
		url,
	)
