"""Quotation checks of package lines (spec 070): what is quoted is what will be billed, so a sold Item's line must carry
the price it was worked out at, once, with no discount on it."""

import frappe
from frappe import _
from frappe.utils import flt

from portal.services import custom_price, package_options, package_parts


def check_package_lines(quotation, method=None) -> None:
	"""Quotation before_submit."""
	rows = [row for row in quotation.items if package_options.is_sold_item(row.item_code)]
	for row in rows:
		check_line(row)
	if rows and flt(quotation.get("discount_amount")):
		frappe.throw(_("A plan quote takes no discount: the plan would bill the full price."))


def check_line(row) -> None:
	parts = package_parts.read(row)
	if parts and parts.get("reason"):
		custom_price.assert_floor(package_options.get_frequency(row.item_code), parts["visit_amount"])
	is_as_quoted = parts and row.qty == 1 and flt(row.rate, 2) == flt(parts["rate"], 2)
	if not is_as_quoted:
		frappe.throw(
			_(
				"Row {0}: {1} must be 1 at the price it was worked out at. Make the quote again to change it."
			).format(row.idx, row.item_code)
		)
