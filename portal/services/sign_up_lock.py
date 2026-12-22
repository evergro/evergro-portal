"""Pay before the portal (spec 064): a customer made by an offer sign-up sees only the Finish your sign-up screen
until the R1 card check, the first month or the year is paid. The flag is one Check on the Customer, set when the
sign-up makes the Customer and cleared by the first saved card or payment. Invited and existing customers never get it."""

import frappe
from frappe import _

FLAG = "custom_sign_up_unpaid"


class SignUpUnpaid(frappe.PermissionError):
	"""A subclass, so the screen can tell it from an expired session and send the customer to pay."""


def is_sign_up_unpaid(customer: str) -> bool:
	return bool(frappe.db.get_value("Customer", customer, FLAG))


def assert_paid(customer: str) -> None:
	if is_sign_up_unpaid(customer):
		frappe.throw(_("Finish your sign-up to open this."), SignUpUnpaid)


def mark_unpaid(customer: str) -> None:
	frappe.db.set_value("Customer", customer, FLAG, 1, update_modified=False)


def clear_on_payment(doc, method=None) -> None:
	"""Document hook for a saved card or a submitted payment: the customer has paid something."""
	customer = doc.get("customer") or (doc.party if doc.get("party_type") == "Customer" else None)
	if customer and is_sign_up_unpaid(customer):
		frappe.db.set_value("Customer", customer, FLAG, 0, update_modified=False)
		make_visits(customer)


def make_visits(customer: str) -> None:
	"""The visits the lock held back, made now so the welcome can name the first one."""
	from portal.services import visit_schedule
	from portal.services.properties import RUNNING_STATUSES

	subscriptions = frappe.get_all(
		"Subscription",
		filters={"party": customer, "custom_create_service_visits": 1, "status": ["in", RUNNING_STATUSES]},
		pluck="name",
		order_by="creation asc",
	)
	for subscription in subscriptions:
		visit_schedule.create_visits_for_subscription(subscription)
