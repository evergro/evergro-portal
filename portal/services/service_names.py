"""What a customer reads for a service (owner, 2026-12-21): "Standard yard maintenance", never a lawn slice or an
internal plan name, with ", weekly" or ", biweekly" where the name stands alone. Display only: no Item, Plan,
Subscription or invoice record is changed."""

import frappe
from frappe import _
from frappe.utils import flt

from portal.services import package_options
from portal.services.offer_catalogue import CALL_OUT_ITEM, GREENCARE, LAWN
from portal.services.offer_pricing import (
	ADD_ON_GROUP,
	ADD_ON_SUFFIX,
	FREQUENCY_WORDS,
	PACKAGE_GROUP,
	get_frequency_for_visits,
)
from portal.services.visit_budget import VISITS_FIELD

SLICE_ITEMS = [*LAWN, "SVC-PAVE", "SVC-BEDS", CALL_OUT_ITEM]
# The plans staff made before the offer's packages, by their item. Their item and plan names are internal
LEGACY_LAWN = ("SRV-MAINT-WEEKLY", "SRV-MAINT-BIWEEKLY")
LEGACY_ESTATE = "SRV-MAINT-ESTATE"
LEGACY_PROPERTY_PREFIX = "SRV-MAINT-PROP"
PAVEMENT_WEEDS = "SRV-PAVE-WEED-ADDON"


def get_item(item_code: str) -> tuple[str, str]:
	return frappe.get_cached_value("Item", item_code, ["item_name", "item_group"]) or ("", "")


def get_service_label(item_code: str) -> str | None:
	"""The maintenance service the item is billed for, or None when the item has a name of its own."""
	item_name, group = get_item(item_code)
	if group == PACKAGE_GROUP:
		# An Item sold is named with "Yard Maintenance" and its frequency already; the package's own name is used
		definition = package_options.get_definition(item_code)
		name = item_name if definition == item_code else get_item(definition)[0]
		if package_options.is_hand_priced(item_code):
			return _("{0} property maintenance").format(name)
		return _("{0} yard maintenance").format(name)
	if item_code in SLICE_ITEMS:
		return _("Yard maintenance")
	if item_code in LEGACY_LAWN:
		return _("Standard yard maintenance")
	if item_code == LEGACY_ESTATE:
		return _("Estate maintenance")
	if item_code.startswith(LEGACY_PROPERTY_PREFIX):
		return _("Standard property maintenance")
	return None


def get_item_label(item_code: str) -> str:
	"""Any item in the customer's words."""
	label = get_service_label(item_code)
	if label:
		return label
	if item_code == PAVEMENT_WEEDS:
		return _("Hard surface weed control")
	item_name, group = get_item(item_code)
	if group == ADD_ON_GROUP:
		return ADD_ON_SUFFIX.sub("", item_name)
	return item_name or item_code


def add_frequency(label: str, visits: int | None) -> str:
	"""The name where it stands alone: "Standard yard maintenance, weekly". Monthly and unknown add nothing."""
	frequency = get_frequency_for_visits(visits)
	return f"{label}, {_(FREQUENCY_WORDS[frequency]).lower()}" if frequency else label


def get_plan_visits(subscription: str) -> dict:
	"""Visits a month of each item the subscription's plans bill."""
	plans = frappe.get_all("Subscription Plan Detail", filters={"parent": subscription}, pluck="plan")
	return dict(
		frappe.get_all(
			"Subscription Plan",
			filters={"name": ["in", plans or [""]]},
			fields=["item", VISITS_FIELD],
			as_list=True,
		)
	)


def get_row_visits(rows: list, plan_visits: dict) -> int | None:
	"""How often a line's service comes: from its subscription's plan, else a package line's quantity (a quote or
	order, where the quantity is the visits a month)."""
	package = next((row for row in rows if get_item(row.item_code)[1] == PACKAGE_GROUP), None)
	row = package or rows[0]
	return plan_visits.get(row.item_code) or (package.qty if package and not plan_visits else None)


def get_line_groups(items: list) -> list[tuple[str | None, list]]:
	"""The invoice's rows as the customer reads them: a package, its slices and its GreenCare are one service."""
	package = next((row for row in items if get_item(row.item_code)[1] == PACKAGE_GROUP), None)
	groups: list[tuple[str | None, list]] = []
	by_label: dict[str, list] = {}
	for row in items:
		label = get_service_label(row.item_code)
		if package and (row.item_code in [*SLICE_ITEMS, *GREENCARE] or row is package):
			label = get_service_label(package.item_code)
		if not label:
			groups.append((None, [row]))
		elif label in by_label:
			by_label[label].append(row)
		else:
			by_label[label] = [row]
			groups.append((label, by_label[label]))
	return groups


def get_grouped_row(label: str | None, rows: list, plan_visits: dict):
	"""A copy of the group's first row under the customer's name, with the group's total. The stored rows keep theirs."""
	first = rows[0]
	name = (
		add_frequency(label, get_row_visits(rows, plan_visits)) if label else get_item_label(first.item_code)
	)
	if len(rows) == 1 and name == first.item_name:
		return first
	row = frappe.get_doc(first.as_dict())
	row.item_code = row.item_name = row.description = name
	if len(rows) > 1:
		amount = sum(flt(line.amount) for line in rows)
		row.qty = 1
		row.rate = row.amount = row.net_rate = row.net_amount = row.price_list_rate = amount
		row.discount_percentage = row.discount_amount = 0
	return row


def get_customer_lines(doc) -> list:
	"""The rows of a Sales Invoice (or order) as the customer reads them."""
	plan_visits = get_plan_visits(doc.subscription) if doc.get("subscription") else {}
	return [get_grouped_row(label, rows, plan_visits) for label, rows in get_line_groups(doc.items)]


def set_print_lines(doc, method=None, print_settings=None) -> None:
	"""Sales Invoice before_print: every print and PDF shows the customer's lines. In memory only, as ERPNext's own
	"group same items" does: a print loads its own copy of the document."""
	doc.items = get_customer_lines(doc)
