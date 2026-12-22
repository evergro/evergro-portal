"""Your price on a customer's own property, and Start this plan (spec 028 Decisions 14 and 15)."""

import frappe
from frappe import _
from frappe.utils import getdate

from portal.services import (
	custom_price,
	offer_pricing,
	offer_subscription,
	once_off_order,
	properties,
	property_quotation,
)
from portal.services.area_pricing import FREQUENCIES

AUTHORIZATION = "Paystack Customer Authorization"


class NoSavedCard(frappe.ValidationError):
	"""The customer needs a card with recurring consent first. A subclass, so the screen can open the card page."""


def get_offer(address_name: str, customer: str) -> dict | None:
	"""None while a plan runs (Decision 14: existing plans keep their price). Unverified: no price yet."""
	if properties.get_plans(address_name, customer):
		return None
	address = frappe.get_doc("Address", address_name)
	if not address.custom_lawn_verified or not address.custom_lawn_area:
		return {
			"isVerified": bool(address.custom_lawn_verified),
			"packages": [],
			"fortnightlyPackages": [],
			"recommendationId": None,
			"addOns": [],
			"startDates": [],
			"hasCard": False,
		}
	weekly = property_quotation.get_property_prices(address, "Weekly")
	return {
		"isVerified": True,
		"packages": weekly["packages"],
		"fortnightlyPackages": property_quotation.get_property_prices(address, "Fortnightly")["packages"],
		"recommendationId": weekly["recommendationId"],
		"addOns": [{**add_on, "isSuggested": False} for add_on in get_offered_add_ons(weekly["addOns"])],
		"startDates": [str(day) for day in get_start_dates(address)],
		"hasCard": has_card(customer),
	}


def get_offered_add_ons(add_ons: list[dict]) -> list[dict]:
	"""No clean-up on a property page: it is offered only when the customer says the lawn has not been cut in a month,
	and this page does not ask (owner, 2026-12-21)."""
	return [add_on for add_on in add_ons if add_on["id"] != offer_pricing.CLEAN_UP]


def get_start_dates(address) -> list:
	# A property outside every zone has no visit day: the screen says to contact us
	return offer_subscription.get_start_dates(address.name) if address.custom_route_zone else []


def has_card(customer: str) -> bool:
	"""A card the customer agreed may be charged every month (spec 009)."""
	return bool(frappe.db.exists(AUTHORIZATION, {"customer": customer, "active": 1, "recurring_consent": 1}))


def start_plan(
	address_name: str, customer: str, package: str, frequency: str, add_ons: list, start_date
) -> dict:
	"""The same subscription staff start from a quote. The caller checked the property is the customer's."""
	if frequency not in FREQUENCIES:
		frappe.throw(_("Choose weekly or every two weeks."))
	if not has_card(customer):
		frappe.throw(_("Add a card first, so the monthly invoice is paid on time."), NoSavedCard)
	if custom_price.is_custom(customer, address_name):
		frappe.throw(custom_price.get_agreed_message())
	if offer_pricing.CLEAN_UP in (add_ons or []):
		frappe.throw(_("Please contact us to book a clean-up."))
	address = frappe.get_doc("Address", address_name)
	if str(getdate(start_date)) not in [str(day) for day in get_start_dates(address)]:
		frappe.throw(_("Choose one of the start days shown."))
	lines = property_quotation.get_lines(address, package, frequency, add_ons)
	result = offer_subscription.make_subscription(
		customer, address_name, lines, start_date, ignore_permissions=True
	)
	# A clean-up is done and invoiced on the first visit day, as at sign-up (spec 045 Decision 8)
	once_off = [line for line in lines if line["item_code"] in result["onceOff"]]
	if once_off:
		once_off_order.make_order(customer, address_name, once_off, start_date)
	return properties.get_property(address_name, customer)
