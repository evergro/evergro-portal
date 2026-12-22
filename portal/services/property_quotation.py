"""Prices and quote lines for a verified property (spec 028). The same engine as the offer flow prices it, from the
areas the server worked out of the Address's own shapes, never from a browser."""

import frappe
from frappe import _
from frappe.utils import flt

from portal.services import (
	lead_customer,
	lead_party,
	offer_catalogue,
	offer_pricing,
	offer_quote,
	offers,
	pricing,
	quote_choices,
)
from portal.services.area_pricing import FREQUENCIES, SETTINGS

STAFF_ROLES = {"Sales User", "Sales Manager", "System Manager"}
# The recommendation without answers is the measurement floor (spec 026 rule)
NO_ANSWERS = {"packages": [], "answers": [], "addOns": []}


class PropertyNotPriced(frappe.ValidationError):
	pass


def assert_staff() -> None:
	# only_for is skipped in tests, so the roles are checked here
	if STAFF_ROLES.isdisjoint(frappe.get_roles()):
		raise frappe.PermissionError


def get_areas(address) -> dict:
	return {
		"Lawn": flt(address.custom_lawn_area),
		"Paving": flt(address.custom_paving_area),
		"Garden beds": flt(address.custom_beds_area),
	}


def assert_verified(address) -> None:
	if not address.custom_lawn_verified:
		frappe.throw(
			_("Tick Verified by staff on {0} before it is priced.").format(address.name), PropertyNotPriced
		)
	if flt(address.custom_lawn_area) <= 0:
		frappe.throw(_("Address {0} has no lawn drawn.").format(address.name), PropertyNotPriced)


def get_property_prices(address, frequency: str) -> dict:
	"""The three packages for the frequency, the recommended one, and the add-ons that have a price."""
	areas = get_areas(address)
	packages = offer_pricing.get_packages(areas, frequency)
	recommendation = offer_quote.get_recommendation(packages, areas, NO_ANSWERS, [])
	return {
		"frequency": frequency,
		"packages": packages,
		"recommendationId": recommendation["packageId"],
		"addOns": [
			add_on for add_on in offer_pricing.get_add_ons(areas) if add_on["perMonth"] or add_on["onceOff"]
		],
	}


def get_lines(address, package_id: str, frequency: str, add_ons: list[str]) -> list[dict]:
	"""The lines of a verified property, for staff and a customer's own property."""
	assert_verified(address)
	return get_drawing_lines(address, package_id, frequency, add_ons)


def get_drawing_lines(address, package_id: str, frequency: str, add_ons: list[str]) -> list[dict]:
	"""A month of the package: the package line, each slice's m² times the visits, the flat monthly item, the call-out
	top-up in cents and the add-ons. The lines add up to the package's price a month plus the add-ons. The drawing may
	be unchecked only at sign-up (spec 029 Decision 10: staff verify it after, and a big change is phoned)."""
	if flt(address.custom_lawn_area) <= 0:
		frappe.throw(_("Address {0} has no lawn drawn.").format(address.name), PropertyNotPriced)
	prices = get_property_prices(address, frequency)
	package = next((row for row in prices["packages"] if row["id"] == package_id), None)
	if not package or package["isQuote"]:
		frappe.throw(
			_("{0} has no price for this property. Quote it by hand.").format(package_id), PropertyNotPriced
		)
	visits = package["visitsPerMonth"]
	lines = [get_package_line(package)]
	lines += [get_slice_line(line, visits) for line in package["lines"]]
	if package["monthlyExtraItem"]:
		lines.append(make_line(package["monthlyExtraItem"], 1, package["monthlyExtra"]))
	lines += get_call_out_lines(package)
	lines += [get_add_on_line(add_on, prices["addOns"]) for add_on in add_ons or []]
	return lines


def get_choice_lines(
	address, package_id: str, frequency: str, add_ons: list[str], dearer_than: float = 0
) -> list[dict]:
	"""The lines of a quote with plan options: every priced package at both frequencies, each option's lines grouped
	under its id, the recommended one first and flagged, then the add-ons every plan shares. Each option is what the
	offer page shows for the same areas and frequency (spec 061 Decision 3). With `dearer_than`, only the options that
	cost more a month than that (an upgrade, spec 065)."""
	assert_verified(address)
	prices = {name: get_property_prices(address, name) for name in FREQUENCIES}
	order = [frequency, *(name for name in FREQUENCIES if name != frequency)]
	lines = []
	for name in order:
		for package in prices[name]["packages"]:
			if package["isQuote"] or flt(package["perMonth"]) <= dearer_than:
				continue
			is_recommended = package["id"] == package_id and name == frequency
			lines += get_option_lines(address, package["id"], name, is_recommended)
	if not any(line["custom_is_recommended"] for line in lines):
		frappe.throw(
			_("{0} has no price for this property. Quote it by hand.").format(package_id), PropertyNotPriced
		)
	lines += [get_add_on_line(add_on, prices[frequency]["addOns"]) for add_on in add_ons or []]
	return lines


def get_option_lines(address, package_id: str, frequency: str, is_recommended: bool) -> list[dict]:
	option = quote_choices.make_option_id(package_id, frequency)
	return [
		{**line, "custom_choice_group": option, "custom_is_recommended": int(is_recommended)}
		for line in get_drawing_lines(address, package_id, frequency, [])
	]


def make_line(item_code: str, qty: float, rate: float, description: str | None = None) -> dict:
	return {
		"item_code": item_code,
		"qty": qty,
		"rate": rate,
		"uom": frappe.db.get_value("Item", item_code, "stock_uom"),
		"description": description or frappe.db.get_value("Item", item_code, "item_name"),
	}


def get_package_line(package: dict) -> dict:
	description = _("{0}, {1} visits a month").format(package["name"], package["visitsPerMonth"])
	# Its quantity is the visits a month, so the quote says the frequency and the subscription reads it back
	return make_line(package["id"], package["visitsPerMonth"], 0, description)


def get_slice_line(line: dict, visits: int) -> dict:
	description = _("{0}: {1} m² a visit, {2} visits a month").format(line["label"], line["quantity"], visits)
	return make_line(line["item"], line["quantity"] * visits, line["rate"], description)


def get_call_out_lines(package: dict) -> list[dict]:
	"""The difference up to the minimum call-out, in whole cents at R0.01, so the quantity is a whole number."""
	top_up = round((flt(package["perVisit"]) - sum(flt(line["amount"]) for line in package["lines"])) * 100)
	if top_up <= 0:
		return []
	unit = pricing.get_selling_rate(offer_catalogue.CALL_OUT_ITEM)
	if flt(unit, 2) != offer_catalogue.CALL_OUT_UNIT_PRICE:
		frappe.throw(
			_("Item {0} needs a Standard Selling price of R0.01 a unit.").format(
				offer_catalogue.CALL_OUT_ITEM
			),
			PropertyNotPriced,
		)
	# One line brings the slices to the package's visit price: the call-out minimum, the fortnightly uplift, and what
	# Standard adds (spec 060 Decision 11)
	reason = (
		_("Flower bed maintenance and hard surface weed control")
		if package["id"] == offer_pricing.STANDARD
		else _("Top-up to the price of the visit")
	)
	description = _("{0}: R{1} a visit, {2} visits a month").format(
		reason, f"{top_up / 100:,.2f}", package["visitsPerMonth"]
	)
	return [make_line(offer_catalogue.CALL_OUT_ITEM, top_up * package["visitsPerMonth"], unit, description)]


def get_add_on_line(add_on_id: str, add_ons: list[dict]) -> dict:
	add_on = next((row for row in add_ons if row["id"] == add_on_id), None)
	if not add_on:
		frappe.throw(_("Add-on {0} has no price.").format(add_on_id), PropertyNotPriced)
	if add_on["onceOff"]:
		return make_line(add_on_id, 1, add_on["onceOff"], _("{0}, once-off").format(add_on["name"]))
	if add_on["area"]:
		# The m² as the quantity at the rate per m², so the subscription row bills the same rand (spec 045 Decision 4)
		area = add_on["area"]
		description = _("{0}: {1} m² of {2}, a month").format(
			add_on["name"], area["squareMetres"], _(area["measure"])
		)
		return make_line(add_on_id, area["squareMetres"], area["rate"], description)
	return make_line(add_on_id, 1, add_on["perMonth"], _("{0}, a month").format(add_on["name"]))


def make_quotation(
	address_name: str, package_id: str, frequency: str, add_ons: list[str], dearer_than: float = 0
) -> str:
	"""A Draft Quotation for staff to check and submit, with every plan as an option and `package_id` at `frequency` the
	recommended one. The property is the shipping address, where the work is done."""
	address = frappe.get_doc("Address", address_name)
	address.check_permission("read")
	if frequency not in FREQUENCIES:
		frappe.throw(_("Choose weekly or every two weeks."))
	quotation_to, party = get_party(address)
	quotation = frappe.get_doc(
		{
			"doctype": "Quotation",
			"quotation_to": quotation_to,
			"party_name": party,
			"order_type": "Sales",
			"selling_price_list": pricing.PRICE_LIST,
			"shipping_address_name": address.name,
			"campaign": get_campaign(address),
			"items": get_choice_lines(address, package_id, frequency, add_ons, dearer_than),
		}
	)
	quotation.insert()
	return quotation.name


def get_party(address) -> tuple[str, str]:
	"""The Customer of the property, else its Lead: ERPNext makes the Customer when the quote is accepted (spec 062)."""
	customer = lead_customer.get_link(address, "Customer")
	if customer:
		return "Customer", customer
	lead = lead_customer.get_link(address, lead_customer.LEAD)
	if not lead:
		frappe.throw(_("Address {0} is linked to no customer and no Lead.").format(address.name))
	return "Lead", lead


def get_campaign(address) -> str | None:
	"""The Campaign of the lead's latest offer request (spec 025), kept on the Lead's own campaign field."""
	lead = lead_customer.get_link(address, lead_customer.LEAD)
	return lead_party.get_campaign(lead) if lead else None
