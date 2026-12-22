"""Desk methods for staff: price a verified property, make its customer and its quotation (spec 028)."""

import json

import frappe
from frappe import _

from portal.services import (
	area_open,
	custom_price,
	lead_customer,
	offer_subscription,
	property_quotation,
	quick_quote,
	quote_link,
	visit_changes,
	visit_closing,
	visit_reminder,
)


def get_address(address: str, permission: str = "read"):
	property_quotation.assert_staff()
	doc = frappe.get_doc("Address", address)
	doc.check_permission(permission)
	return doc


@frappe.whitelist(methods=["GET"])
def get_property_prices(address: str, frequency: str = "Weekly") -> dict:
	doc = get_address(address)
	property_quotation.assert_verified(doc)
	return property_quotation.get_property_prices(doc, frequency)


@frappe.whitelist(methods=["POST"])
def make_customer_from_lead(address: str) -> str:
	doc = get_address(address, "write")
	property_quotation.assert_verified(doc)
	frappe.has_permission("Customer", "create", throw=True)
	return lead_customer.make_customer_from_lead(doc)


@frappe.whitelist(methods=["POST"])
def make_quotation(address: str, package: str, frequency: str, add_ons: str | list | None = None) -> str:
	get_address(address)
	add_ons = json.loads(add_ons) if isinstance(add_ons, str) else add_ons
	return property_quotation.make_quotation(address, package, frequency, add_ons or [])


@frappe.whitelist(methods=["GET"])
def get_quick_quote_form() -> dict:
	property_quotation.assert_staff()
	return quick_quote.get_form()


@frappe.whitelist(methods=["POST"])
def make_quick_quote(address: str, options: str | list, reason: str, greencare: str | None = None) -> str:
	"""A quote at prices typed by hand (spec 070). No drawing is needed."""
	get_address(address)
	frappe.has_permission("Quotation", "create", throw=True)
	return quick_quote.make(address, frappe.parse_json(options), reason, greencare)


def get_priced_subscription(subscription: str):
	property_quotation.assert_staff()
	doc = frappe.get_doc("Subscription", subscription)
	doc.check_permission("write")
	return doc


@frappe.whitelist(methods=["POST"])
def set_price_by_hand(subscription: str, price: float, reason: str, greencare: str | None = None) -> str:
	return custom_price.set_by_hand(get_priced_subscription(subscription), price, greencare, reason)


@frappe.whitelist(methods=["POST"])
def return_to_rate_card(subscription: str) -> str:
	return custom_price.return_to_rate_card(get_priced_subscription(subscription))


@frappe.whitelist(methods=["POST"])
def get_quote_link(quotation: str) -> str:
	"""The customer's link of a submitted quote, for staff to send themselves (spec 052). POST: a quote without a share
	key yet gets one."""
	property_quotation.assert_staff()
	doc = frappe.get_doc("Quotation", quotation)
	doc.check_permission("read")
	if doc.docstatus != 1:
		frappe.throw(_("Only a submitted quote has a link."))
	return quote_link.get_quote_link(doc.name)


@frappe.whitelist(methods=["GET"])
def get_start_dates(quotation: str) -> list:
	property_quotation.assert_staff()
	doc = frappe.get_doc("Quotation", quotation)
	doc.check_permission("read")
	return offer_subscription.get_start_dates(doc.shipping_address_name)


@frappe.whitelist(methods=["POST"])
def start_subscription(quotation: str, start_date: str) -> dict:
	property_quotation.assert_staff()
	frappe.has_permission("Subscription", "create", throw=True)
	return offer_subscription.start_subscription(quotation, start_date)


@frappe.whitelist(methods=["POST"])
def accept_reschedule(visit: str) -> str:
	"""Moves the visit to the date the customer asked for (spec 042). Returns the new visit."""
	return visit_changes.accept(visit)


@frappe.whitelist(methods=["POST"])
def decline_reschedule(visit: str, reason: str) -> None:
	visit_changes.decline(visit, reason)


@frappe.whitelist(methods=["POST"])
def reschedule_visit(visit: str, date: str, reason: str) -> str:
	"""Marks the visit Rescheduled and makes an identical one on the date (spec 056). Returns the new visit."""
	return visit_changes.reschedule(visit, visit_changes.parse_date(date), reason)


@frappe.whitelist(methods=["POST"])
def close_visits(visits: str | list) -> dict:
	"""Marks the visits Completed (spec 072). Returns the closed ones and the ones left, with why."""
	result = visit_closing.complete(frappe.parse_json(visits))
	visit_reminder.update_todos()
	return result


@frappe.whitelist(methods=["POST"])
def mark_visits_not_done(visits: str | list, reason: str) -> dict:
	result = visit_closing.mark_not_done(frappe.parse_json(visits), reason)
	visit_reminder.update_todos()
	return result


def get_zone(zone: str, permission: str):
	property_quotation.assert_staff()
	doc = frappe.get_doc("Route Zone", zone)
	doc.check_permission(permission)
	return doc


@frappe.whitelist(methods=["GET"])
def get_area_open_preview(zone: str) -> list:
	"""Who would get the area-open messages for the zone: nothing is sent."""
	get_zone(zone, "read")
	return area_open.get_preview(zone)


@frappe.whitelist(methods=["POST"])
def send_area_open_messages(zone: str, leads: str | list) -> dict:
	"""The approve action: sends to the listed leads that are still waiting inside the zone and not yet told."""
	get_zone(zone, "write")
	frappe.has_permission("Lead", "write", throw=True)
	return area_open.approve(zone, frappe.parse_json(leads) if isinstance(leads, str) else leads)
