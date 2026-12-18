"""One plan of a customer, for the self-service pause, change and cancel flows (spec 061 Phase 6)."""

import frappe
from frappe import _
from frappe.utils import add_days, getdate

from portal.services import closures, properties
from portal.services.serializers import get_visit_date_text

SETTINGS = "Evergro Portal Settings"


def get_owned_subscription(name: str, customer: str):
	"""A subscription that is not the customer's reads the same as one that does not exist, so names cannot be probed."""
	row = frappe.db.get_value("Subscription", name, ["party_type", "party", "status"], as_dict=True)
	if not row or row.party_type != "Customer" or row.party != customer:
		frappe.throw(_("Not found"), frappe.DoesNotExistError)
	if row.status not in properties.RUNNING_STATUSES:
		frappe.throw(_("This plan is not running."), frappe.ValidationError)
	return frappe.get_doc("Subscription", name)


def get_setting(field: str):
	return frappe.db.get_single_value(SETTINGS, field)


def get_date_text(day) -> str:
	return get_visit_date_text(getdate(day))


def get_money_text(amount) -> str:
	# Imported here: the events read Home, which reads the visit generator, which reads this module
	from portal.services.notification_events import get_money

	return get_money(amount)


def get_next_period_start(subscription):
	"""The first day not yet billed. ERPNext rolls the period on when it makes an invoice, so the paid month ends the day
	before."""
	return max(getdate(subscription.current_invoice_start), getdate())


def get_paid_until(subscription):
	"""The last day of the month the customer has already been billed for: the latest invoice's end, else the day before
	the first billing."""
	to_date = frappe.db.get_value(
		subscription.invoice_document_type,
		{"subscription": subscription.name, "docstatus": 1},
		"to_date",
		order_by="to_date desc",
	)
	return getdate(to_date) if to_date else add_days(get_next_period_start(subscription), -1)


def get_monthly_price(subscription) -> float:
	rows = [{"plan": row.plan, "qty": row.qty} for row in subscription.plans]
	return get_rows_price(rows, subscription.party)


def get_rows_price(rows: list[dict], customer: str) -> float:
	# Imported here: member_offer_plans builds on the visit generator, which reads this module
	from portal.services import member_offer_plans

	return member_offer_plans.get_monthly_price(rows, customer)


def get_property_text(subscription) -> str:
	address = subscription.get("custom_service_address")
	return properties.get_property_text(address) if address else _("your property")


def is_closed_between(start, end) -> bool:
	return closures.overlaps_closure(start, end)


def get_plans(customer: str) -> list[dict]:
	"""The customer's running plans, one card each, with what is happening to them."""
	from portal.services import plan_contact, plan_pause

	names = frappe.get_all(
		"Subscription",
		filters={"party_type": "Customer", "party": customer, "status": ["in", properties.RUNNING_STATUSES]},
		pluck="name",
		order_by="start_date asc",
	)
	cards = []
	for name in names:
		subscription = frappe.get_doc("Subscription", name)
		if not subscription.get("custom_service_address"):
			continue
		cards.append(
			{
				"id": name,
				"property": get_property_text(subscription),
				"perMonth": round(get_monthly_price(subscription), 2),
				"isEnding": bool(subscription.cancel_at_period_end),
				"endsOnText": get_date_text(get_paid_until(subscription))
				if subscription.cancel_at_period_end
				else None,
				"pause": plan_pause.get_state(subscription),
				"alsoNotify": plan_contact.get_state(subscription),
				"pendingChangeText": get_date_text(subscription.custom_pending_change_from)
				if subscription.get("custom_pending_change_from")
				else None,
			}
		)
	return cards
