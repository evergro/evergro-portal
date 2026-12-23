"""Staff's quick quote (spec 070 Phase 3): packages at prices typed by hand, for a property that need not be drawn yet.
It needs a Route Zone to be accepted, like any plan."""

import json

import frappe
from frappe import _

from portal.services import (
	custom_price,
	offer_catalogue,
	offer_subscription,
	package_options,
	pricing,
	property_quotation,
	quote_choices,
)
from portal.services.area_pricing import VISITS_PER_MONTH


def get_form() -> dict:
	"""What the dialog offers: each Item sold with its floor, and the GreenCare sizes."""
	return {
		"options": [
			{
				"item": row.item,
				"package": row.package,
				"frequency": row.frequency,
				"name": offer_subscription.get_item_name(row.item),
				"floor": custom_price.get_floor(row.frequency),
			}
			for row in package_options.get_options()
		],
		"greencare": list(offer_catalogue.GREENCARE),
	}


def get_line(option: dict, reason: str, greencare: str | None) -> dict:
	item = option.get("item") or package_options.get_sold_item(option["package"], option["frequency"])
	if not item or not package_options.is_sold_item(item):
		frappe.throw(_("No item is set up to sell {0}. Please contact us.").format(item or option["package"]))
	package, frequency = package_options.get_definition(item), package_options.get_frequency(item)
	parts = custom_price.get_parts(package, frequency, option["price"], greencare, reason)
	description = _("{0}, {1} visits a month").format(
		offer_subscription.get_item_name(item), VISITS_PER_MONTH[frequency]
	)
	return {
		**property_quotation.make_line(item, 1, parts["rate"], description),
		"price_list_rate": parts["rate"],
		"custom_price_parts": json.dumps(parts),
		"custom_price_basis": custom_price.get_basis(reason),
		"custom_choice_group": quote_choices.make_option_id(package, frequency),
	}


def make(address_name: str, options: list[dict], reason: str, greencare: str | None = None) -> str:
	"""A Draft Quotation with an option for each priced package, the first one recommended."""
	address = frappe.get_doc("Address", address_name)
	address.check_permission("read")
	lines = [get_line(option, reason, greencare) for option in options if option.get("price")]
	if not lines:
		frappe.throw(_("Give at least one price."))
	# The quote page offers one choice for each package and frequency
	if len({line["custom_choice_group"] for line in lines}) < len(lines):
		frappe.throw(_("Price the yard or the property package, not both at the same frequency."))
	for index, line in enumerate(lines):
		line["custom_is_recommended"] = int(index == 0)
	quotation_to, party = property_quotation.get_party(address)
	quotation = frappe.get_doc(
		{
			"doctype": "Quotation",
			"quotation_to": quotation_to,
			"party_name": party,
			"order_type": "Sales",
			"selling_price_list": pricing.PRICE_LIST,
			"shipping_address_name": address.name,
			"campaign": property_quotation.get_campaign(address),
			"items": lines,
		}
	)
	quotation.insert()
	return quotation.name
