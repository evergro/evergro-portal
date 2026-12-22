"""Start again after an unpaid sign-up was cancelled (spec 064 Phase 3): a new plan from the old one, for the person
who is logged in as that customer. The offer form stays refused for a known email, so this is their way back."""

import frappe
from frappe import _

from portal.services import (
	offer_sign_up,
	offer_subscription,
	once_off_order,
	sign_up_blockers,
	sign_up_chase,
)


class CannotRestart(frappe.ValidationError):
	pass


def restart(customer: str) -> None:
	# Locked, so a double tap makes one plan
	frappe.db.get_value("Customer", customer, "name", for_update=True)
	if not sign_up_chase.is_cancelled(customer):
		frappe.throw(_("There is no cancelled sign-up to start again."), CannotRestart)
	old = get_cancelled_plan(customer)
	zone = frappe.db.get_value("Address", old.custom_service_address, "custom_route_zone")
	if not zone:
		frappe.throw(_("Please phone or WhatsApp us to start your plan again."), CannotRestart)
	start = offer_subscription.get_zone_start_dates(zone, 1)[0]
	frappe.db.set_value("Customer", customer, "disabled", 0)
	make_plan(old, start)
	make_once_off_order(customer, old.custom_service_address, start)
	offer_sign_up.set_billing_day(customer, str(start))


def get_cancelled_plan(customer: str):
	newest = sign_up_blockers.get_subscriptions(customer)[0]
	return frappe.get_doc("Subscription", newest.name)


def make_plan(old, start) -> None:
	rows = [
		{
			"plan": row.plan,
			"qty": row.qty,
			"custom_first_invoice_discount_percent": row.get("custom_first_invoice_discount_percent"),
		}
		for row in old.plans
	]
	frappe.get_doc(
		{
			"doctype": "Subscription",
			"party_type": "Customer",
			"party": old.party,
			"company": old.company,
			"start_date": start,
			"generate_invoice_at": old.generate_invoice_at,
			"plans": rows,
			"custom_service_address": old.custom_service_address,
			"custom_create_service_visits": 1,
		}
	).insert(ignore_permissions=True)


def make_once_off_order(customer: str, address: str, start) -> None:
	"""The once-off work of the cancelled order, at the price the customer accepted."""
	cancelled = frappe.get_all(
		"Sales Order",
		filters={"customer": customer, "docstatus": 2},
		pluck="name",
		order_by="creation desc",
		limit=1,
	)
	if not cancelled:
		return
	lines = frappe.get_all(
		"Sales Order Item",
		filters={"parent": cancelled[0]},
		fields=["item_code", "qty", "rate", "description"],
		order_by="idx asc",
	)
	once_off_order.make_order(customer, address, lines, start)
