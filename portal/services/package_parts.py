"""What one package line remembers about its price (spec 070 Decision 10): the figures other features work from, and in
words how the price was made. Kept on the quote line for staff, and copied to the customer's Item Price. No customer
sees either."""

import json

import frappe
from frappe import _
from frappe.utils import flt, nowdate

SETTINGS = "Evergro Portal Settings"
PARTS_FIELD, BASIS_FIELD = "custom_price_parts", "custom_price_basis"


def get_parts(package: dict) -> dict:
	"""`package` is one priced package of `offer_pricing.get_packages`."""
	extra = flt(package["monthlyExtra"]) if package["monthlyExtraItem"] else 0
	return {
		"rate": flt(package["perMonth"], 2),
		"visit_amount": flt(flt(package["perMonth"]) - extra, 2),
		"referral_base": get_referral_base(package),
		"extra_item": package["monthlyExtraItem"],
	}


def get_referral_base(package: dict) -> float:
	"""A month of the measured work a referral discounts: the slices of the referral item group."""
	group = frappe.db.get_single_value(SETTINGS, "referral_item_group")
	visits = package["visitsPerMonth"]
	amounts = [
		flt(flt(line["rate"], 2) * line["quantity"] * visits, 2)
		for line in package["lines"]
		if frappe.db.get_value("Item", line["item"], "item_group") == group
	]
	return flt(sum(amounts), 2)


def get_basis(package: dict, areas: dict) -> str:
	text = _("Rate card {0}: lawn {1} m², paving {2} m², beds {3} m². R{4} a visit, {5} visits a month.")
	parts = [
		text.format(
			nowdate(), *get_area_texts(areas), f"{package['perVisit']:,.2f}", package["visitsPerMonth"]
		)
	]
	if package["monthlyExtraItem"]:
		parts.append(_("GreenCare R{0} a month.").format(f"{package['monthlyExtra']:,.2f}"))
	return " ".join(parts)


def get_area_texts(areas: dict) -> list[str]:
	return [f"{flt(areas.get(measure)):,.0f}" for measure in ("Lawn", "Paving", "Garden beds")]


def read(line) -> dict:
	"""The parts of a quote row or a line dict, {} when it has none."""
	value = line.get(PARTS_FIELD)
	return json.loads(value) if value else {}
