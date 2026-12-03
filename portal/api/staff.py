"""Desk methods for staff: price a verified property, make its customer and its quotation (spec 028)."""

import json

import frappe

from portal.services import lead_customer, offer_subscription, property_quotation, visit_changes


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
