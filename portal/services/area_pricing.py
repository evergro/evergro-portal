import frappe
from frappe import _
from frappe.utils import flt

BAND = "Lawn Area Band"
FREQUENCIES = ("Weekly", "Fortnightly")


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
