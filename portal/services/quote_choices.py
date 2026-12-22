"""Quote lines the customer picks one of: a plan and its frequency (spec 061 Decision 3).

A row's `custom_choice_group` holds an option id such as `plan:PKG-STANDARD:Weekly`. The text before the first colon is
the group; every row with the same whole text is one option, and exactly one option of a group is kept at accept. Rows
without it are common to every option. Only recommended options count in the quote's total, so a hand-built quote and
an accepted one both read as one plan."""

import frappe
from frappe import _
from frappe.utils import flt

PLAN_GROUP = "plan"
SEPARATOR = ":"
TOTAL_FIELDS = (
	"total",
	"base_total",
	"net_total",
	"base_net_total",
	"total_qty",
	"grand_total",
	"base_grand_total",
	"rounded_total",
	"base_rounded_total",
	"total_taxes_and_charges",
	"base_total_taxes_and_charges",
)


class InvalidChoice(frappe.ValidationError):
	pass


def make_option_id(package: str, frequency: str) -> str:
	return SEPARATOR.join((PLAN_GROUP, package, frequency))


def get_group(option: str) -> str:
	return option.split(SEPARATOR, 1)[0]


def get_option(row) -> str | None:
	return row.get("custom_choice_group") or None


def get_groups(quotation) -> dict[str, list[str]]:
	"""Each group with its options, in the order of the quote."""
	groups: dict[str, list[str]] = {}
	for row in quotation.items:
		option = get_option(row)
		if option and option not in groups.setdefault(get_group(option), []):
			groups[get_group(option)].append(option)
	return groups


def get_recommended(quotation) -> list[str]:
	"""One option for each group: the one staff flagged, else the first."""
	flagged = {
		get_option(row) for row in quotation.items if get_option(row) and row.get("custom_is_recommended")
	}
	picked = []
	for options in get_groups(quotation).values():
		picked.append(next((option for option in options if option in flagged), options[0]))
	return picked


def get_chosen(quotation, choices) -> list[str]:
	"""The customer's option for every group, checked against what the quote holds. Nothing sent means the recommended
	ones; one option of each group and no other is accepted, so a changed id or a second pick is refused."""
	groups = get_groups(quotation)
	if not groups:
		if choices:
			raise_invalid()
		return []
	if not choices:
		return get_recommended(quotation)
	if not isinstance(choices, list) or any(not isinstance(choice, str) for choice in choices):
		raise_invalid()
	known = {option for options in groups.values() for option in options}
	chosen_groups = [get_group(choice) for choice in choices]
	if (
		not set(choices) <= known
		or len(set(chosen_groups)) != len(choices)
		or set(chosen_groups) != set(groups)
	):
		raise_invalid()
	return choices


def raise_invalid():
	frappe.throw(_("Choose one plan from this quote."), InvalidChoice)


def get_kept_rows(quotation, chosen: list[str]) -> list:
	return [row for row in quotation.items if not get_option(row) or get_option(row) in chosen]


def is_counted(row) -> bool:
	return not get_option(row) or bool(row.get("custom_is_recommended"))


def get_counted_rows(quotation, status: str) -> list:
	"""The rows a page shows. An open quote offers every option; after that only the recommended one stays (an accepted
	quote has already lost the options that were not taken)."""
	if status in ("open", "accepted"):
		return list(quotation.items)
	return [row for row in quotation.items if is_counted(row)]


def set_total_of_counted(quotation, method=None) -> None:
	"""Quotation validate, after ERPNext priced every row: the totals follow the recommended option alone."""
	counted = [row for row in quotation.items if is_counted(row)]
	if len(counted) == len(quotation.items):
		return
	every_row = quotation.items
	quotation.items = counted
	try:
		quotation.calculate_taxes_and_totals()
		# ERPNext wrote the words from the first pass, before the totals followed the counted rows
		quotation.set_total_in_words()
	finally:
		quotation.items = every_row


def keep_chosen(quotation, chosen: list[str]) -> None:
	"""Accept: the options that were not taken leave the accepted quote and its total follows what was taken."""
	dropped = [row.name for row in quotation.items if get_option(row) and get_option(row) not in chosen]
	if not dropped:
		return
	frappe.db.delete("Quotation Item", {"name": ["in", dropped]})
	quotation.reload()
	for index, row in enumerate(quotation.items, 1):
		frappe.db.set_value("Quotation Item", row.name, "idx", index, update_modified=False)
	for row in quotation.items:
		if get_option(row):
			row.custom_is_recommended = 1
			frappe.db.set_value("Quotation Item", row.name, "custom_is_recommended", 1, update_modified=False)
	quotation.calculate_taxes_and_totals()
	for fieldname in TOTAL_FIELDS:
		frappe.db.set_value(
			"Quotation", quotation.name, fieldname, quotation.get(fieldname), update_modified=False
		)


def get_choices(quotation) -> list[dict]:
	"""The options for the page: each with its package, frequency and the month it costs (spec 061)."""
	recommended = get_recommended(quotation)
	prices: dict[str, float] = {}
	for row in quotation.items:
		option = get_option(row)
		if option and not row.get("custom_is_optional"):
			prices[option] = flt(prices.get(option, 0) + flt(row.amount), 2)
	return [
		{
			"id": option,
			"group": get_group(option),
			"packageId": option.split(SEPARATOR)[1],
			"label": frappe.db.get_value("Item", option.split(SEPARATOR)[1], "item_name"),
			"frequency": option.split(SEPARATOR)[2],
			"perMonth": price,
			"isRecommended": option in recommended,
		}
		for option, price in prices.items()
	]
