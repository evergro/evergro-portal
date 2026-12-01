import frappe
from frappe import _
from frappe.utils import flt

from portal.services import area_rates

BAND = "Lawn Area Band"
SETTINGS = "Evergro Portal Settings"
FREQUENCIES = ("Weekly", "Fortnightly")
# What weekly and fortnightly mean: the monthly fee pays 4 visits a month, 48 a year (spec 019 Decision 13)
VISITS_PER_MONTH = {"Weekly": 4, "Fortnightly": 2}
PER_SQUARE_METRE = "Per m²"
SLICED = "Sliced per m²"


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
	method = frappe.db.get_single_value(SETTINGS, "pricing_method")
	plans = []
	if flt(grass_area) > 0:
		plans = get_plans_for_method(method, grass_area)
	return {
		"method": method,
		"plans": plans,
		"weedControl": get_weed_control_price(paving_area),
	}


def get_plans_for_method(method: str, grass_area: float) -> list[dict]:
	if method == "Bands":
		return get_band_plans(grass_area)
	return get_sliced_plans(grass_area) if method == SLICED else get_square_metre_plans(grass_area)


def get_sliced_plans(grass_area: float) -> list[dict]:
	"""The lawn alone, priced by slices, with the call-out minimum. Packages add more in offer_pricing."""
	settings = frappe.db.get_singles_dict(SETTINGS)
	rows = [row for row in area_rates.get_rate_rows() if row["measure"] == "Lawn"]
	weekly = area_rates.get_sliced_amount(rows, grass_area)
	uplift = 1 + flt(settings.get("fortnightly_uplift_percent")) / 100
	plans = []
	for frequency in FREQUENCIES:
		per_visit = weekly * (uplift if frequency == "Fortnightly" else 1)
		minimum = flt(settings.get(f"{frequency.lower()}_minimum_per_visit"))
		if weekly > 0:
			plans.append(make_plan_price(frequency, max(per_visit, minimum), VISITS_PER_MONTH[frequency]))
	return plans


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
