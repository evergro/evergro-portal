"""Sliced rates per m² (spec 025). A rate applies to the part of the area inside its slice, like tax brackets.

The slice limits live on Evergro Portal Settings. The money lives only in the Price List: each slice's rate is the
Item Price of its Item in the Standard Selling list that is valid today, so a dated increase is a new Item Price."""

import frappe
from frappe.utils import flt, getdate, nowdate

SETTINGS = "Evergro Portal Settings"
SLICE = "Area Rate Slice"
PRICE_LIST = "Standard Selling"
MEASURES = {"Lawn": "grass", "Paving": "paving", "Garden beds": "beds", "Hedge": "hedge"}


def get_rate(item: str, on: str | None = None) -> float | None:
	"""The Item Price of the item that is valid on a day (today by default). The newest valid_from wins. None: no price."""
	today = getdate(on or nowdate())
	prices = frappe.get_all(
		"Item Price",
		filters={"item_code": item, "price_list": PRICE_LIST, "selling": 1},
		fields=["price_list_rate", "valid_from", "valid_upto"],
		order_by="valid_from desc",
	)
	for price in prices:
		if price.valid_from and getdate(price.valid_from) > today:
			continue
		if price.valid_upto and getdate(price.valid_upto) < today:
			continue
		return flt(price.price_list_rate)
	return None


def get_rate_rows(on: str | None = None) -> list[dict]:
	"""The slices with their limits from the settings and their rate from the Price List (None when it has none)."""
	rows = frappe.get_all(
		SLICE,
		filters={"parent": SETTINGS, "parenttype": SETTINGS},
		fields=["item", "measure", "from_area", "to_area", "is_flat_monthly_price"],
		order_by="idx",
	)
	for row in rows:
		row["rate"] = get_rate(row["item"], on)
	return rows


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
				return row["rate"]
	return None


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
					"quantity": flt(quantity, 2),
					"rate": flt(row["rate"], 4),
					"amount": flt(quantity * flt(row["rate"]), 2),
				}
			)
	return lines
