"""What the three packages and the add-ons cost for a measured property (spec 025)."""

import frappe
from frappe import _
from frappe.utils import flt

from portal.services import area_rates, pricing
from portal.services.area_pricing import FREQUENCIES, SETTINGS, VISITS_PER_MONTH

PACKAGE_GROUP = "Offer Packages"
ADD_ON_GROUP = "Offer Add-ons"


def get_packages(areas: dict, frequency: str) -> list[dict]:
	"""Every package, cheapest first, priced for the areas ({'Lawn': m², 'Paving': m², 'Garden beds': m²})."""
	if frequency not in FREQUENCIES:
		frappe.throw(_("Choose weekly or fortnightly."))
	rows = area_rates.get_rate_rows()
	return [get_package_price(package, rows, areas, frequency) for package in get_package_items()]


def get_package_items() -> list[dict]:
	return frappe.get_all(
		"Item",
		filters={"item_group": PACKAGE_GROUP, "disabled": 0},
		fields=["name", "item_name", "description"],
		order_by="idx asc, name asc",
	)


def get_package_price(package: dict, rows: list[dict], areas: dict, frequency: str) -> dict:
	items = frappe.get_all(
		"Product Bundle Item", filters={"parent": package["name"]}, fields=["item_code"], order_by="idx"
	)
	by_measure, included, flat_rows = {}, [], []
	for item in items:
		item_rows = [row for row in rows if row["item"] == item.item_code]
		if not item_rows:
			included.append(frappe.db.get_value("Item", item.item_code, "item_name"))
		elif any(row["is_flat_monthly_price"] for row in item_rows):
			flat_rows += item_rows
		else:
			by_measure.setdefault(item_rows[0]["measure"], []).extend(item_rows)
	lines = [get_line(measure, measure_rows, areas) for measure, measure_rows in by_measure.items()]
	slices = [
		line
		for measure, measure_rows in by_measure.items()
		for line in area_rates.get_slice_lines(measure_rows, flt(areas.get(measure)))
	]
	has_missing_price = any(row["rate"] is None for row in rows if row["item"] in item_codes(items))
	return make_package(package, lines, included, flat_rows, areas, frequency, slices, has_missing_price)


def item_codes(items: list) -> set:
	return {item.item_code for item in items}


def get_line(measure: str, measure_rows: list[dict], areas: dict) -> dict:
	"""One line for each measured area, however many items its slices are spread over."""
	area = flt(areas.get(measure))
	return {
		"measure": measure,
		"label": get_measure_label(measure),
		"area": area,
		"perVisit": area_rates.get_sliced_amount(measure_rows, area),
	}


def get_measure_label(measure: str) -> str:
	return {
		"Lawn": _("Mowing and edging"),
		"Paving": _("Hard surface blowing"),
		"Garden beds": _("Garden bed turning and weeding"),
		"Hedge": _("Hedge and brush trim"),
	}[measure]


def make_package(
	package, lines, included, flat_rows, areas, frequency, slices, has_missing_price=False
) -> dict:
	"""A package with flat monthly items and no flat price for this lawn size is quoted by hand."""
	settings = frappe.db.get_singles_dict(SETTINGS)
	weekly = sum(line["perVisit"] for line in lines)
	if frequency == "Fortnightly":
		weekly *= 1 + flt(settings.get("fortnightly_uplift_percent")) / 100
	per_visit = max(weekly, flt(settings.get(f"{frequency.lower()}_minimum_per_visit")))
	flat_row = area_rates.get_flat_monthly_row(flat_rows, flt(areas.get("Lawn"))) if flat_rows else None
	flat = (flat_row or {}).get("rate") if flat_rows else 0
	is_quote = flat is None or weekly <= 0 or has_missing_price
	return {
		"id": package["name"],
		"name": package["item_name"],
		"tagline": package["description"] or "",
		"frequency": frequency,
		"visitsPerMonth": VISITS_PER_MONTH[frequency],
		"includes": [*[line["label"] for line in lines], *included, *get_flat_labels(flat_rows)],
		# One line for each slice item with its m², the shape an invoice can show; `measures` is the total of each area
		"lines": slices,
		"measures": [{**line, "perVisit": flt(line["perVisit"], 2)} for line in lines],
		"hasMonthlyExtra": bool(flat_rows),
		"monthlyExtra": flt(flat, 2) if flat else 0,
		# The flat monthly item for this lawn's size (GreenCare small, medium or large): the quote's line
		"monthlyExtraItem": flat_row["item"] if flat_row and flat else None,
		"perVisit": None if is_quote else flt(per_visit, 2),
		"perMonth": None if is_quote else flt(per_visit * VISITS_PER_MONTH[frequency] + flat, 2),
		"isQuote": is_quote,
	}


def get_flat_labels(flat_rows: list[dict]) -> list[str]:
	"""GreenCare is one product in three sizes: the customer reads it once, under its first size's name."""
	names = {row["item"] for row in flat_rows}
	return [frappe.db.get_value("Item", sorted(names)[0], "item_name")] if names else []


def get_add_ons() -> list[dict]:
	"""Items staff put in the Offer Add-ons group. A price is shown only when staff entered one."""
	items = frappe.get_all(
		"Item",
		filters={"item_group": ADD_ON_GROUP, "disabled": 0},
		fields=["name", "item_name", "description"],
	)
	rows = area_rates.get_rate_rows()
	return [get_add_on(item, rows) for item in items]


def get_add_on(item, rows: list[dict]) -> dict:
	"""An item with a slice is priced per m², so its Item Price is a rate. Otherwise the item's unit says what the
	price buys: a Month is paid every month, anything else once (the clean-up)."""
	rate = get_add_on_rate(item.name, rows)
	price = None if rate else flt(pricing.get_selling_rate(item.name), 2) or None
	is_monthly = pricing.is_monthly(item.name)
	return {
		"id": item.name,
		"name": item.item_name,
		"description": item.description or "",
		"perMonth": price if is_monthly else None,
		"onceOff": None if is_monthly else price,
		"ratePerSquareMetre": rate,
	}


def get_add_on_rate(item_code: str, rows: list[dict]) -> float | None:
	rates = [row["rate"] for row in rows if row["item"] == item_code and not row["is_flat_monthly_price"]]
	return flt(rates[0], 2) if rates else None
