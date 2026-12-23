"""What the quote's print format shows (spec 061, Decisions 3 and 22).

The page and the PDF must read the same: the total counts the lines of the recommended plan and the lines every plan
shares, never an optional extra nobody ticked and never the other plans. The other plans are printed under their own
heading, "Other options", with what each costs a month."""

import re
from html import unescape

import frappe
from frappe import _
from frappe.utils import flt, fmt_money, strip_html

from portal.services import quote_choices
from portal.services.offer_pricing import FREQUENCY_WORDS

PRINT_FORMAT = "Quotation Plan"


def get_line_text(description: str | None) -> str:
	"""A quote line's description on one line. Desk types it as a list, so its points get a comma between them."""
	text = re.sub(r"</(?:li|p|div)>|<br\s*/?>", "\n", description or "")
	parts = [" ".join(part.split()) for part in unescape(strip_html(text)).split("\n")]
	return re.sub(r"([.!?:;,]),", r"\1", ", ".join(part for part in parts if part))


def get_row(row, currency: str) -> dict:
	return {
		"name": row.item_name or row.item_code,
		"description": get_line_text(row.description),
		"qty": flt(row.qty),
		"amount": fmt_money(flt(row.amount, 2), currency=currency),
	}


def get_option_label(rows: list) -> str:
	"""Package and frequency of an option, for example "Premium, Biweekly"."""
	_group, code, frequency = quote_choices.get_option(rows[0]).split(quote_choices.SEPARATOR)
	package = frappe.db.get_value("Item", code, "item_name")
	return f"{package}, {_(FREQUENCY_WORDS[frequency])}"


def get_other_options(quotation) -> list[dict]:
	"""Every option that is not the recommended one, with what it costs a month (its priced, non-optional rows)."""
	options: dict[str, list] = {}
	for row in quotation.items:
		if not quote_choices.is_counted(row):
			options.setdefault(quote_choices.get_option(row), []).append(row)
	currency = quotation.currency
	return [
		{
			"label": get_option_label(rows),
			"perMonth": fmt_money(
				flt(sum(flt(row.amount) for row in rows if not row.get("custom_is_optional")), 2),
				currency=currency,
			),
		}
		for rows in options.values()
	]


def get_quote_print_data(quotation) -> dict:
	"""Counted lines, optional extras, the other options and the total the page shows."""
	currency = quotation.currency
	counted = [row for row in quotation.items if quote_choices.is_counted(row)]
	included = [row for row in counted if not row.get("custom_is_optional")]
	return {
		"lines": [get_row(row, currency) for row in included],
		"extras": [get_row(row, currency) for row in counted if row.get("custom_is_optional")],
		"otherOptions": get_other_options(quotation),
		"total": fmt_money(flt(sum(flt(row.amount) for row in included), 2), currency=currency),
	}
