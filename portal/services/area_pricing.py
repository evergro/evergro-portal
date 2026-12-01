import frappe
from frappe import _
from frappe.utils import flt

BAND = "Lawn Area Band"
SETTINGS = "Evergro Portal Settings"
FREQUENCIES = ("Weekly", "Fortnightly")
# What weekly and fortnightly mean: the monthly fee pays 4 visits a month, 48 a year (spec 019 Decision 13)
VISITS_PER_MONTH = {"Weekly": 4, "Fortnightly": 2}
PER_SQUARE_METRE = "Per m²"


def get_band(area: float | None) -> str | None:
	"""The band whose range holds the area. None when there is no area or no band covers it: the office quotes by hand."""
	area = flt(area)
	if area <= 0:
		return None
	bands = frappe.get_all(
		BAND, filters={"from_area": ["<=", area], "to_area": [">", area]}, pluck="name", limit=1
	)
	return bands[0] if bands else None


def get_band_price(band: str, frequency: str) -> float | None:
	"""The cost of the band's plan for the frequency. None until staff price it."""
	if frequency not in FREQUENCIES:
		frappe.throw(_("Unknown frequency."), frappe.ValidationError)
	plan = frappe.db.get_value("Lawn Area Band Plan", {"parent": band, "frequency": frequency}, "plan")
	return flt(frappe.db.get_value("Subscription Plan", plan, "cost")) if plan else None


def set_area_band(address, method=None) -> None:
	"""Address validate hook: the band always follows the area."""
	address.custom_area_band = get_band(address.get("custom_lawn_area"))


def is_band_pricing() -> bool:
	return frappe.db.get_single_value(SETTINGS, "pricing_method") == "Bands"


def get_area_price(grass_area: float | None, paving_area: float | None) -> dict:
	"""The plans a lawn of this size can have and their prices, and weed control on the paving.

	Empty plans mean the office quotes by hand (no grass, no rate or no band plan)."""
	is_bands = is_band_pricing()
	plans = []
	if flt(grass_area) > 0:
		plans = get_band_plans(grass_area) if is_bands else get_square_metre_plans(grass_area)
	return {
		"method": "Bands" if is_bands else PER_SQUARE_METRE,
		"plans": plans,
		"weedControl": get_weed_control_price(paving_area),
	}


def get_square_metre_plans(grass_area: float) -> list[dict]:
	settings = frappe.db.get_singles_dict(SETTINGS)
	plans = []
	for frequency in FREQUENCIES:
		rate = flt(settings.get(f"{frequency.lower()}_rate_per_square_metre"))
		if rate <= 0:
			continue
		minimum = flt(settings.get(f"{frequency.lower()}_minimum_per_visit"))
		plans.append(
			make_plan_price(frequency, max(rate * flt(grass_area), minimum), VISITS_PER_MONTH[frequency])
		)
	return plans


def get_band_plans(grass_area: float) -> list[dict]:
	band = get_band(grass_area)
	if not band:
		return []
	rows = frappe.get_all(
		"Lawn Area Band Plan", filters={"parent": band, "plan": ["is", "set"]}, fields=["frequency", "plan"]
	)
	plans = []
	for row in sorted(rows, key=lambda row: FREQUENCIES.index(row.frequency)):
		cost, visits = frappe.db.get_value("Subscription Plan", row.plan, ["cost", "custom_visits_per_month"])
		plans.append(
			make_plan_price(row.frequency, flt(cost) / (visits or VISITS_PER_MONTH[row.frequency]), visits)
		)
	return plans


def make_plan_price(frequency: str, per_visit: float, visits_per_month: int) -> dict:
	return {
		"frequency": frequency,
		"visitsPerMonth": visits_per_month,
		"perVisit": flt(per_visit, 2),
		"perMonth": flt(per_visit * visits_per_month, 2),
	}


def get_weed_control_price(paving_area: float | None) -> float | None:
	rate = flt(frappe.db.get_single_value(SETTINGS, "weed_control_rate_per_square_metre"))
	return flt(rate * flt(paving_area), 2) if rate > 0 and flt(paving_area) > 0 else None
