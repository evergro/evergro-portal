"""One plan of a customer, for the self-service pause and upgrade (spec 061 Phase 6, spec 065)."""

from urllib.parse import quote

import frappe
from frappe import _
from frappe.utils import add_days, getdate

from portal.services import properties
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


def get_monthly_price(subscription) -> float | None:
	rows = [{"plan": row.plan, "qty": row.qty} for row in subscription.plans]
	return get_rows_price(rows, subscription)


def get_rows_price(rows: list[dict], subscription) -> float | None:
	"""What the rows cost a month on this subscription's property."""
	# Imported here: member_offer_plans builds on the visit generator, which reads this module
	from portal.services import member_offer_plans

	return member_offer_plans.get_subscription_price(rows, subscription)


def get_property_text(subscription) -> str:
	address = subscription.get("custom_service_address")
	return properties.get_property_text(address) if address else _("your property")


def get_plan_link(subscription) -> str:
	"""The plan lives on its property in the portal."""
	return f"/portal/account/properties/{quote(subscription.get('custom_service_address') or '', safe='')}"


def get_state(subscription) -> dict:
	"""What is happening to a plan: ending, paused or waiting to change. The property page shows it beside the plan."""
	from portal.services import plan_pause, plan_upgrade

	return {
		"isEnding": bool(subscription.cancel_at_period_end),
		"endsOnText": get_date_text(get_paid_until(subscription))
		if subscription.cancel_at_period_end
		else None,
		"pause": plan_pause.get_state(subscription),
		"pendingChangeText": get_date_text(subscription.custom_pending_change_from)
		if subscription.get("custom_pending_change_from")
		else None,
		"canUpgrade": plan_upgrade.can_upgrade(subscription),
	}


def get_plans(customer: str) -> list[dict]:
	"""The customer's running plans, one card each, with what is happening to them."""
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
				"propertyId": subscription.custom_service_address,
				"property": get_property_text(subscription),
				"perMonth": None if (price := get_monthly_price(subscription)) is None else round(price, 2),
				**get_state(subscription),
			}
		)
	return cards
