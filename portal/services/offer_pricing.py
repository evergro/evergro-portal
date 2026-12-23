"""What the three packages and the add-ons cost for a measured property (spec 025)."""

import re

import frappe
from frappe import _
from frappe.utils import flt, strip_html_tags

from portal.services import area_rates, offer_catalogue, package_options, pricing
from portal.services.area_pricing import FREQUENCIES, SETTINGS, VISITS_PER_MONTH

PACKAGE_GROUP = "Offer Packages"
ADD_ON_GROUP = "Offer Add-ons"
# The clean-up is priced from the property's weekly Premium month (spec 045)
CLEAN_UP = "SRV-CLEANUP"
ESSENTIAL = "PKG-ESSENTIAL"
STANDARD = "PKG-STANDARD"
PREMIUM = "PKG-PREMIUM"
DEFAULT_STANDARD_POSITION = 70
# The catalogue's add-on items end in "- Monthly Add-On" (older ones in "Add On"); the customer reads the service only
# (spec 040)
ADD_ON_SUFFIX = re.compile(r"\s*(-\s*)?(\bmonthly\s+)?\badd[- ]on$", re.IGNORECASE)
# The customer's word for every 2 weeks; the stored value stays Fortnightly (spec 060 Decision 2)
FREQUENCY_WORDS = {"Weekly": "Weekly", "Fortnightly": "Biweekly"}


def get_packages(areas: dict, frequency: str, card: dict | None = None) -> list[dict]:
	"""Every package, cheapest first, priced for the areas ({'Lawn': m², 'Paving': m², 'Garden beds': m²}) from the
	card, today's by default."""
	if frequency not in FREQUENCIES:
		frappe.throw(_("Choose weekly or every two weeks."))
	card = card or area_rates.get_card()
	packages = [get_package_price(package, card, areas, frequency) for package in get_package_items()]
	return set_standard_price(packages)


def get_package_name(item_name: str, frequency: str) -> str:
	"""`Standard Yard Maintenance - Biweekly`: the name on the page, the quote and the plan (spec 060 Decision 1)."""
	return _("{0} Yard Maintenance - {1}").format(item_name, _(FREQUENCY_WORDS[frequency]))


def get_frequency_for_visits(visits: int | float | None) -> str | None:
	return {4: "Weekly", 2: "Fortnightly"}.get(int(visits or 0))


def get_plain_description(html: str | None, sentences: int = 2, limit: int = 260) -> str:
	"""An item's description as plain text of at most two sentences. A list from Desk reads as sentences, one a line."""
	text = re.sub(r"</(li|p|div)>|<br\s*/?>", ". ", html or "")
	text = re.sub(r"\s+", " ", strip_html_tags(text)).strip()
	text = re.sub(r"([.!?:])(\s*\.)+", r"\1", text)
	parts = re.split(r"(?<=[.!?])\s+", text)
	short = " ".join(part for part in parts[:sentences] if part)
	return short if len(short) <= limit else short[: limit - 1].rstrip(" ,;") + "…"


def get_package_plan_name(item: str, frequency: str, interval: str = "Month") -> str:
	"""The Subscription Plan's name: the package name, and ', paid yearly' for the yearly twin."""
	name = get_package_name(frappe.db.get_value("Item", item, "item_name"), frequency)
	return _("{0}, paid yearly").format(name) if interval == "Year" else name


def set_standard_price(packages: list[dict]) -> list[dict]:
	"""Standard sits between Essential and Premium, `standard_price_position_percent` of the way up (spec 060 Decision
	10), and bills as Essential's slices plus a top-up. It never waits for garden beds to be drawn. A lawn too big for a
	GreenCare size has its Premium quoted by hand, so Standard is then measured to Premium with the biggest size."""
	biggest = {package["id"]: package.pop("perMonthAtBiggestSize") for package in packages}
	by_id = {package["id"]: package for package in packages}
	essential, standard, premium = (by_id.get(code) for code in (ESSENTIAL, STANDARD, PREMIUM))
	top = premium and (premium["perMonth"] or biggest[PREMIUM])
	if not (essential and standard and top) or essential["isQuote"]:
		return packages
	position = flt(frappe.db.get_single_value(SETTINGS, "standard_price_position_percent"))
	position = position or DEFAULT_STANDARD_POSITION
	visits = standard["visitsPerMonth"]
	month = essential["perMonth"] + (top - essential["perMonth"]) * position / 100
	per_visit = flt(month / visits, 2)
	standard.update(
		{
			"perVisit": per_visit,
			"perMonth": flt(per_visit * visits, 2),
			"lines": essential["lines"],
			"isQuote": False,
			"hasMonthlyExtra": False,
			"monthlyExtra": 0,
			"monthlyExtraItem": None,
		}
	)
	return packages


def get_package_items() -> list[dict]:
	"""The package definitions; the Items sold for them share their group (spec 070 Decision 4)."""
	sold = package_options.get_sold_items()
	return frappe.get_all(
		"Item",
		filters={"item_group": PACKAGE_GROUP, "disabled": 0, "name": ["not in", sold or [""]]},
		fields=["name", "item_name", "description"],
		order_by="idx asc, name asc",
	)


def get_package_price(package: dict, card: dict, areas: dict, frequency: str) -> dict:
	rows = card["rows"]
	items = frappe.get_all(
		"Product Bundle Item", filters={"parent": package["name"]}, fields=["item_code"], order_by="idx"
	)
	by_measure, included, flat_rows = {}, [], []
	for item in items:
		item_rows = [row for row in rows if row["item"] == item.item_code]
		if not item_rows:
			included.append(
				(get_rank(item.item_code), frappe.db.get_value("Item", item.item_code, "item_name"))
			)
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
	minimum = card["minimums"][frequency]
	return make_package(
		package, lines, included, flat_rows, areas, frequency, slices, minimum, has_missing_price
	)


def item_codes(items: list) -> set:
	return {item.item_code for item in items}


def get_line(measure: str, measure_rows: list[dict], areas: dict) -> dict:
	"""One line for each measured area, however many items its slices are spread over."""
	area = flt(areas.get(measure))
	return {
		"measure": measure,
		"label": get_measure_label(measure),
		"items": [row["item"] for row in measure_rows],
		"area": area,
		"perVisit": area_rates.get_sliced_amount(measure_rows, area),
	}


def get_measure_label(measure: str) -> str:
	return {
		"Lawn": _("Mowing and edging"),
		"Paving": _("Hard surface blowing"),
		"Garden beds": _("Flower bed maintenance: turning and weeding"),
		"Hedge": _("Hedge and brush trim"),
	}[measure]


def make_package(
	package, lines, included, flat_rows, areas, frequency, slices, minimum, has_missing_price=False
) -> dict:
	"""A package with flat monthly items and no flat price for this lawn size is quoted by hand."""
	settings = frappe.db.get_singles_dict(SETTINGS)
	weekly = sum(line["perVisit"] for line in lines)
	if frequency == "Fortnightly":
		weekly *= 1 + flt(settings.get("fortnightly_uplift_percent")) / 100
	per_visit = max(weekly, minimum)
	flat_row = area_rates.get_flat_monthly_row(flat_rows, flt(areas.get("Lawn"))) if flat_rows else None
	flat = (flat_row or {}).get("rate") if flat_rows else 0
	is_quote = flat is None or weekly <= 0 or has_missing_price
	month = per_visit * VISITS_PER_MONTH[frequency]
	biggest = max((flt(row["rate"]) for row in flat_rows), default=0)
	is_too_big = flat is None and weekly > 0 and biggest > 0 and not has_missing_price
	return {
		"id": package["name"],
		"name": get_package_name(package["item_name"], frequency),
		"label": package["item_name"],
		"tagline": package["description"] or "",
		"frequency": frequency,
		"visitsPerMonth": VISITS_PER_MONTH[frequency],
		"includes": get_includes(lines, included, flat_rows),
		# One line for each slice item with its m², the shape an invoice can show; `measures` is the total of each area
		"lines": slices,
		"measures": [
			{key: value for key, value in line.items() if key != "items"}
			| {"perVisit": flt(line["perVisit"], 2)}
			for line in lines
		],
		"hasMonthlyExtra": bool(flat_rows),
		"monthlyExtra": flt(flat, 2) if flat else 0,
		# The flat monthly item for this lawn's size (GreenCare small, medium or large): the quote's line
		"monthlyExtraItem": flat_row["item"] if flat_row and flat else None,
		"perVisit": None if is_quote else flt(per_visit, 2),
		"perMonth": None if is_quote else flt(month + flat, 2),
		# Only for `set_standard_price`, which takes it out
		"perMonthAtBiggestSize": flt(month + biggest, 2) if is_too_big else None,
		"isQuote": is_quote,
	}


def get_rank(item_code: str) -> int:
	order = offer_catalogue.WORK_ORDER
	return order.index(item_code) if item_code in order else len(order)


def get_includes(lines: list[dict], included: list[tuple], flat_rows: list[dict]) -> list[str]:
	"""Every line of work the package does, in the catalogue's order: the measured work, the benefits it lists and the
	monthly GreenCare, so a package reads the same wherever it is shown."""
	ranked = [(min(get_rank(item) for item in line["items"]), line["label"]) for line in lines]
	ranked += included
	ranked += [(get_rank(row["item"]), label) for row, label in get_flat_labels(flat_rows)]
	return [label for _rank, label in sorted(ranked, key=lambda pair: pair[0])]


def get_flat_labels(flat_rows: list[dict]) -> list[str]:
	"""GreenCare is one product in three sizes: the customer reads it once, under its first size's name."""
	if not flat_rows:
		return []
	first = min(flat_rows, key=lambda row: flt(row["from_area"]))
	return [(first, frappe.db.get_value("Item", first["item"], "item_name"))]


def get_add_ons(areas: dict | None = None) -> list[dict]:
	"""Items staff put in the Offer Add-ons group. A price is shown only when staff entered one. With the drawn areas the
	clean-up and the per m² add-ons are priced for the property (spec 045); without them the Item Price stands."""
	items = frappe.get_all(
		"Item",
		filters={
			"item_group": ADD_ON_GROUP,
			"disabled": 0,
			"name": ["not in", offer_catalogue.RETIRED_ADD_ONS],
		},
		fields=["name", "item_name", "description"],
	)
	rows = area_rates.get_rate_rows()
	return [get_add_on(item, rows, areas) for item in items]


def get_add_on(item, rows: list[dict], areas: dict | None = None) -> dict:
	"""An item with a slice is priced per m², so its Item Price is a rate. Otherwise the item's unit says what the
	price buys: a Month is paid every month, anything else once (the clean-up)."""
	rate = get_add_on_rate(item.name, rows)
	is_monthly = pricing.is_monthly(item.name)
	name = ADD_ON_SUFFIX.sub("", item.item_name)
	description = get_plain_description(item.description)
	add_on = {
		"id": item.name,
		"name": name,
		# A description that only repeats the name explains nothing
		"description": ""
		if description.rstrip(".").lower() in (name.lower(), item.item_name.lower())
		else description,
		"perMonth": None,
		"onceOff": None,
		"ratePerSquareMetre": rate,
		"area": None,
		"missingMeasure": None,
	}
	if rate:
		return add_on
	area_price = get_area_price(item.name, areas)
	if area_price:
		return {**add_on, **area_price}
	price = get_price(item.name, areas)
	return {**add_on, "perMonth": price if is_monthly else None, "onceOff": None if is_monthly else price}


def get_price(item_code: str, areas: dict | None) -> float | None:
	if item_code == CLEAN_UP and areas is not None:
		percent = flt(frappe.db.get_single_value(SETTINGS, "clean_up_percent_of_premium"))
		if percent:
			return get_clean_up_price(areas, percent)
	return flt(pricing.get_selling_rate(item_code), 2) or None


def get_clean_up_price(areas: dict, percent: float) -> float | None:
	"""A share of the property's weekly Premium month, 4 visits and GreenCare for its lawn, in whole rand (spec 045
	Decisions 2 and 3). None when Premium is quoted by hand: then the office prices the clean-up too."""
	premium = next((row for row in get_packages(areas, "Weekly") if row["id"] == PREMIUM), None)
	if not premium or premium["perMonth"] is None:
		return None
	return float(round(premium["perMonth"] * percent / 100))


def get_area_price(item_code: str, areas: dict | None) -> dict:
	"""The rate per m² of its Item Price times the whole m² drawn, a month (spec 045 Decision 4). With nothing drawn of
	that area the price waits for the drawing. Empty for an item with no price per m²: its own price stands."""
	measure = pricing.AREA_ADD_ONS.get(item_code)
	rate = pricing.get_selling_rate(item_code, uom=pricing.SQUARE_METRE) if measure else None
	if rate is None:
		return {}
	square_metres = area_rates.get_whole_area((areas or {}).get(measure))
	if not square_metres:
		return {"missingMeasure": measure.lower()}
	return {
		"perMonth": flt(rate * square_metres, 2),
		"area": {"measure": measure.lower(), "squareMetres": square_metres, "rate": flt(rate, 4)},
	}


def get_add_on_rate(item_code: str, rows: list[dict]) -> float | None:
	rates = [row["rate"] for row in rows if row["item"] == item_code and not row["is_flat_monthly_price"]]
	return flt(rates[0], 2) if rates else None
