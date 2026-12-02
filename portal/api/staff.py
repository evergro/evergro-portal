"""Desk methods for staff: price a verified property, make its customer and its quotation (spec 028)."""

import json

import frappe

from portal.services import lead_customer, property_quotation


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
