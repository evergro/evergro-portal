"""Sliced rates per m² (spec 025). A rate applies to the part of the area inside its slice, like tax brackets."""

import frappe
from frappe.utils import flt

SETTINGS = "Evergro Portal Settings"
SLICE = "Area Rate Slice"
MEASURES = {"Lawn": "grass", "Paving": "paving", "Garden beds": "beds", "Hedge": "hedge"}


def get_rate_rows() -> list[dict]:
	return frappe.get_all(
		SLICE,
		filters={"parent": SETTINGS, "parenttype": SETTINGS},
		fields=["item", "measure", "from_area", "to_area", "rate", "is_flat_monthly_price"],
		order_by="idx",
	)


def get_part_in_slice(row: dict, area: float) -> float:
	"""The m² of the area that lie inside the slice: 200 to 600 holds 400 of a 700 m² lawn."""
	upper = flt(row["to_area"]) or area
	return max(0.0, min(flt(area), upper) - flt(row["from_area"]))


def get_sliced_amount(rows: list[dict], area: float) -> float:
	"""Per visit: the sum of rate times the part of the area in each slice. Flat monthly rows are not included."""
	return sum(
		flt(row["rate"]) * get_part_in_slice(row, area) for row in rows if not row["is_flat_monthly_price"]
	)


def get_flat_monthly_price(rows: list[dict], area: float) -> float | None:
	"""The monthly price of the flat row whose range holds the area. None when no row does: the office quotes."""
	for row in rows:
		if row["is_flat_monthly_price"] and flt(row["from_area"]) <= flt(area):
			if not flt(row["to_area"]) or flt(area) < flt(row["to_area"]):
				return flt(row["rate"])
	return None
