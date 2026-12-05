"""What a customer pays when they accept a once-off quote: a deposit, or Pre-pay with a discount (spec 050)."""

import frappe
from frappe.utils import flt

from portal.services.area_pricing import SETTINGS


def get_setting(field: str) -> float:
	return flt(frappe.db.get_single_value(SETTINGS, field))


def get_payment_terms() -> dict:
	return {
		"depositPercent": get_setting("quote_deposit_percent"),
		"prepayPercent": get_setting("prepay_discount_percent"),
		"prepayMinimum": get_setting("prepay_discount_minimum"),
		"prepayUnpaidDays": int(get_setting("prepay_unpaid_days")),
	}


def has_prepay_discount(total: float) -> bool:
	"""Only above the minimum, so a quote of exactly the minimum has no discount."""
	return get_setting("prepay_discount_percent") > 0 and total > get_setting("prepay_discount_minimum")
