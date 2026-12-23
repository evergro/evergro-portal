"""Sliced rates per m² (spec 025). A rate applies to the part of the area inside its slice, like tax brackets.

The slice limits live on Evergro Portal Settings. The money lives only in the Price List: each slice's rate is the
Item Price of its Item in the Standard Selling list that is valid today, so a dated increase is a new Item Price.
Areas are whole m² before they are priced (spec 028 Decision 7): a subscription's quantity is a whole number, so the
offer, the quote and the invoice show the same rand."""

import frappe
from frappe.utils import flt

from portal.services import pricing

SETTINGS = "Evergro Portal Settings"
SLICE = "Area Rate Slice"
PRICE_LIST = pricing.PRICE_LIST
MEASURES = {"Lawn": "grass", "Paving": "paving", "Garden beds": "beds", "Hedge": "hedge"}
# The least a visit costs is the Item Price of these; the settings hold it on a site that has no such price yet
MINIMUM_ITEMS = {"Weekly": "RULE-MIN-VISIT-WEEKLY", "Fortnightly": "RULE-MIN-VISIT-BIWEEKLY"}
MINIMUM_FIELDS = {"Weekly": "weekly_minimum_per_visit", "Fortnightly": "fortnightly_minimum_per_visit"}


def get_rate_rows(on: str | None = None) -> list[dict]:
	"""The slices with their limits from the settings and their rate from the Price List (None when it has none)."""
	rows = frappe.get_all(
		SLICE,
		filters={"parent": SETTINGS, "parenttype": SETTINGS},
		fields=["item", "measure", "from_area", "to_area", "is_flat_monthly_price"],
		order_by="idx",
	)
	for row in rows:
		row["rate"] = pricing.get_selling_rate(row["item"], on)
	return rows


def get_card(on: str | None = None) -> dict:
	"""Everything a package price is worked out from on a day: the slices with their rates and the minimum for a visit.
	A price increase passes a card of its own, so a preview needs nothing written (spec 070)."""
	return {
		"rows": get_rate_rows(on),
		"minimums": {frequency: get_minimum_visit(frequency, on) for frequency in MINIMUM_FIELDS},
	}


def get_minimum_visit(frequency: str, on: str | None = None) -> float:
	price = pricing.get_selling_rate(MINIMUM_ITEMS[frequency], on)
	if price is not None:
		return price
	return flt(frappe.db.get_single_value(SETTINGS, MINIMUM_FIELDS[frequency]))


def get_whole_area(area: float | None) -> int:
	"""Half a square metre and more counts as one: 150.6 m² is 151."""
	return int(flt(area) + 0.5) if flt(area) > 0 else 0


def get_part_in_slice(row: dict, area: float) -> int:
	"""The whole m² of the area that lie inside the slice: 200 to 600 holds 400 of a 700 m² lawn."""
	area = get_whole_area(area)
	upper = flt(row["to_area"]) or area
	return int(max(0, min(area, upper) - flt(row["from_area"])))


def get_sliced_amount(rows: list[dict], area: float) -> float:
	"""Per visit: the sum of rate times the part of the area in each slice. Flat monthly rows are not included."""
	return sum(
		flt(row["rate"]) * get_part_in_slice(row, area) for row in rows if not row["is_flat_monthly_price"]
	)


def get_flat_monthly_row(rows: list[dict], area: float) -> dict | None:
	"""The flat row whose range holds the whole area (GreenCare's size). None when no row does: the office quotes."""
	area = get_whole_area(area)
	for row in rows:
		if row["is_flat_monthly_price"] and flt(row["from_area"]) <= area:
			if not flt(row["to_area"]) or area < flt(row["to_area"]):
				return row
	return None


def get_flat_monthly_price(rows: list[dict], area: float) -> float | None:
	row = get_flat_monthly_row(rows, area)
	return row["rate"] if row else None


def get_slice_lines(rows: list[dict], area: float) -> list[dict]:
	"""One line for each slice item the area reaches, with its m² and its amount, so an invoice can show them."""
	lines = []
	for row in rows:
		if row["is_flat_monthly_price"]:
			continue
		quantity = get_part_in_slice(row, area)
		if quantity > 0:
			lines.append(
				{
					"item": row["item"],
					"label": frappe.db.get_value("Item", row["item"], "item_name"),
					"measure": row["measure"],
					"quantity": quantity,
					"rate": flt(row["rate"], 4),
					"amount": flt(quantity * flt(row["rate"]), 2),
				}
			)
	return lines
