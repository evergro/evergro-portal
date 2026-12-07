"""What spec 060 changes in records that already exist. Every step is safe to run twice and changes a record only while
it still has the text the seed gave it, so an edit by staff stays. Nothing is deleted, and no price, plan row or
subscription changes."""

import frappe

from portal.services import offer_catalogue, offer_pricing, visit_tasks
from portal.services.offer_catalogue import (
	ADD_ON_DESCRIPTIONS,
	HARD_SURFACE_WEEDS,
	PACKAGES,
	RETIRED_ADD_ONS,
)
from portal.services.visit_budget import VISITS_FIELD

OLD_GREENCARE_NAMES = {
	"SVC-GREENCARE-SM": "GreenCare: fertiliser and aeration",
	"SVC-GREENCARE-MED": "GreenCare: fertiliser and aeration, medium lawn",
	"SVC-GREENCARE-LG": "GreenCare: fertiliser and aeration, large lawn",
}
OLD_GREENCARE_TASK = "Lawn fertiliser and aeration"
GREENCARE_TASK = "Lawn fertilization and weed control"
OLD_BEDS_TASK = "Garden bed turning and weeding"
BEDS_TASK = "Flower bed maintenance"
WEED_TASK = "Hard surface weed control"
PACKAGE_TASKS = {
	"PKG-STANDARD": [BEDS_TASK, WEED_TASK],
	"PKG-PREMIUM": [BEDS_TASK, WEED_TASK],
}
OLD_PAVE_ANSWER = {
	"answer_reply": "We can treat those every month.",
	"reason": "Weeds come through your paving, so we added monthly pavement weed control.",
}
NEW_PAVE_ANSWER = {
	"answer_reply": "Standard treats those on every visit.",
	"reason": "Weeds come through your paving, so Standard treats the hard surfaces.",
}


def refresh_package_contents() -> None:
	"""The new benefit item in the Standard and Premium bundles, the descriptions and GreenCare's honest name."""
	offer_catalogue.make_item(
		HARD_SURFACE_WEEDS, "Hard surface weed control", "Nos", offer_catalogue.SERVICES
	)
	for code, _name, _tagline, children in PACKAGES:
		offer_catalogue.make_bundle(code, children)
	replace_description(
		"PKG-STANDARD", offer_catalogue.OLD_STANDARD_DESCRIPTION, offer_catalogue.STANDARD_DESCRIPTION
	)
	replace_description(
		"PKG-PREMIUM", offer_catalogue.OLD_PREMIUM_DESCRIPTION_2, offer_catalogue.PREMIUM_DESCRIPTION
	)
	for code, old_name in OLD_GREENCARE_NAMES.items():
		new_name = next(name for item, name, _unit, _group in offer_catalogue.ITEMS if item == code)
		if frappe.db.get_value("Item", code, "item_name") == old_name:
			frappe.db.set_value("Item", code, {"item_name": new_name, "description": new_name})


def replace_description(code: str, old: str, new: str) -> None:
	if frappe.db.get_value("Item", code, "description") == old:
		frappe.db.set_value("Item", code, "description", new)


def set_add_on_descriptions() -> None:
	"""An add-on with no description of its own, or only its name, gets the plain explanation."""
	for code, text in ADD_ON_DESCRIPTIONS.items():
		name, description = frappe.db.get_value("Item", code, ["item_name", "description"]) or (None, None)
		if name and (not description or description.strip() == name.strip()):
			frappe.db.set_value("Item", code, "description", text)


def refresh_visit_tasks() -> None:
	"""The package and GreenCare task lines for spec 060. A line is added only when the item lacks it, and the old
	GreenCare and bed wording is replaced only where it stands alone."""
	for item, tasks in PACKAGE_TASKS.items():
		for task in tasks:
			add_task(item, task)
	for item in OLD_GREENCARE_NAMES:
		replace_task(item, OLD_GREENCARE_TASK, GREENCARE_TASK)
	replace_task("SVC-BEDS", OLD_BEDS_TASK, BEDS_TASK)
	for subscription in frappe.get_all(
		"Service Visit",
		filters={"status": "Upcoming", "subscription": ["is", "set"]},
		pluck="subscription",
		distinct=True,
	):
		visit_tasks.refresh_future_visits(subscription)


def add_task(item: str, task: str) -> None:
	if not frappe.db.exists("Item", item) or task in visit_tasks.get_item_tasks(item):
		return
	# A child row written directly: the Item form's custom field may not exist before the migrate adds it
	frappe.get_doc(
		{
			"doctype": visit_tasks.TASK,
			"parent": item,
			"parenttype": "Item",
			"parentfield": visit_tasks.ITEM_FIELD,
			"idx": len(visit_tasks.get_item_tasks(item)) + 1,
			"task": task,
		}
	).db_insert()


def replace_task(item: str, old: str, new: str) -> None:
	for name in frappe.get_all(
		visit_tasks.TASK,
		filters={"parent": item, "parenttype": "Item", "parentfield": visit_tasks.ITEM_FIELD, "task": old},
		pluck="name",
	):
		frappe.db.set_value(visit_tasks.TASK, name, "task", new, update_modified=False)


def rename_unused_plans() -> None:
	"""A package plan no Subscription uses takes the new name. One in use keeps its own: renaming it would rewrite a
	customer's subscription (spec 060 Decision 3)."""
	for plan in frappe.get_all(
		"Subscription Plan",
		filters={"item": ["in", [code for code, *_rest in PACKAGES]]},
		fields=["name", "item", "billing_interval", VISITS_FIELD],
	):
		frequency = {4: "Weekly", 2: "Fortnightly"}.get(plan.get(VISITS_FIELD))
		if not frequency or frappe.db.exists("Subscription Plan Detail", {"plan": plan.name}):
			continue
		new_name = offer_pricing.get_package_plan_name(plan.item, frequency, plan.billing_interval)
		if new_name != plan.name and not frappe.db.exists("Subscription Plan", new_name):
			frappe.rename_doc("Subscription Plan", plan.name, new_name, force=True)
			frappe.db.set_value("Subscription Plan", new_name, "plan_name", new_name, update_modified=False)


def rename_unused_greencare_plans() -> None:
	"""The same for GreenCare's plans, whose names carried the old item name."""
	for plan in frappe.get_all(
		"Subscription Plan",
		filters={"item": ["in", offer_catalogue.GREENCARE]},
		fields=["name", "item", "billing_interval"],
	):
		if frappe.db.exists("Subscription Plan Detail", {"plan": plan.name}):
			continue
		new_name = f"{frappe.db.get_value('Item', plan.item, 'item_name')}, monthly"
		if plan.billing_interval == "Year":
			new_name += ", paid yearly"
		if new_name != plan.name and not frappe.db.exists("Subscription Plan", new_name):
			frappe.rename_doc("Subscription Plan", plan.name, new_name, force=True)
			frappe.db.set_value("Subscription Plan", new_name, "plan_name", new_name, update_modified=False)


def fix_question_effects() -> None:
	"""An answer that added a retired add-on now suggests Standard (paving weeds) or does nothing."""
	retired = list(RETIRED_ADD_ONS)
	for row in frappe.get_all(
		"Campaign Question",
		filters={"effect": "Add add-on", "effect_value": ["in", retired]},
		fields=["name", "effect_value", "answer_reply", "reason"],
	):
		values = {"effect": "Nothing", "effect_value": ""}
		if row.effect_value == "SRV-PAVE-WEED-ADDON":
			values = {"effect": "Suggest package", "effect_value": "PKG-STANDARD"}
			values.update(
				{key: NEW_PAVE_ANSWER[key] for key, old in OLD_PAVE_ANSWER.items() if row[key] == old}
			)
		frappe.db.set_value("Campaign Question", row.name, values, update_modified=False)


OLD_FEEDS = "Premium feeds and aerates it."
NEW_FEEDS = "Premium feeds it and controls the weeds."


def fix_question_wording() -> None:
	"""GreenCare is fertilization and lawn weed control only: the reason lines that said "feeds and aerates" say so. Only
	that sentence changes, so the rest of a reason edited in Desk stays."""
	for row in frappe.get_all(
		"Campaign Question", filters={"reason": ["like", f"%{OLD_FEEDS}%"]}, fields=["name", "reason"]
	):
		frappe.db.set_value(
			"Campaign Question",
			row.name,
			"reason",
			row.reason.replace(OLD_FEEDS, NEW_FEEDS),
			update_modified=False,
		)
