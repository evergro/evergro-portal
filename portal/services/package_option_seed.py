"""The six Items sold, their plans and the option table (spec 070 Phase 1). Safe to run twice."""

import frappe

from portal.services import offer_catalogue, offer_subscription, package_options, pricing
from portal.services.offer_pricing import PACKAGE_GROUP, get_package_name

# Definition, then the code part of the Items sold for it
PACKAGES = {"PKG-ESSENTIAL": "ESSENTIAL", "PKG-STANDARD": "STANDARD", "PKG-PREMIUM": "PREMIUM"}
FREQUENCY_CODES = {"Weekly": "WEEKLY", "Fortnightly": "BIWEEKLY"}
OLD_SUFFIX = "(before one line)"


def seed() -> None:
	"""A site that lacks a package definition is left without its Items."""
	offer_catalogue.make_uom(pricing.MONTH)
	for package, code in PACKAGES.items():
		name = frappe.db.get_value("Item", package, "item_name")
		if not name:
			continue
		for frequency, suffix in FREQUENCY_CODES.items():
			item = f"PKG-YARD-{code}-{suffix}"
			offer_catalogue.make_item(item, get_package_name(name, frequency), pricing.MONTH, PACKAGE_GROUP)
			add_option(package, frequency, item)
			free_plan_names(item)
	offer_subscription.seed_plans()
	offer_subscription.seed_yearly_plans()


def add_option(package: str, frequency: str, item: str) -> None:
	if package_options.get_sold_item(package, frequency):
		return
	settings = frappe.get_doc(package_options.SETTINGS)
	settings.append("package_options", {"package": package, "frequency": frequency, "item": item})
	settings.save(ignore_permissions=True)


def free_plan_names(item: str) -> None:
	"""A plan of an earlier shape may hold the Item's name. It is renamed, which keeps every subscription's link to it
	and changes no price."""
	name = frappe.db.get_value("Item", item, "item_name")
	for plan_name in (name, f"{name}, paid yearly"):
		if frappe.db.get_value("Subscription Plan", plan_name, "item") in (None, item):
			continue
		new_name = f"{plan_name} {OLD_SUFFIX}"
		frappe.rename_doc("Subscription Plan", plan_name, new_name, force=True)
		frappe.db.set_value("Subscription Plan", new_name, "plan_name", new_name, update_modified=False)
