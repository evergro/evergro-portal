"""The items, packages and sliced rates of the offer flow, from the business notes (spec 025). Safe to run twice:
each record is made only when missing, and an edit by staff is never overwritten."""

import frappe

SETTINGS = "Evergro Portal Settings"
SERVICES = "Services"
SQUARE_METRE = "Square Meter"

# code, name, unit, group (None: Services)
ITEMS = [
	("SVC-LAWN-SM", "Lawn mowing, first 200 m²", SQUARE_METRE, None),
	("SVC-LAWN-MED", "Lawn mowing, 200 to 600 m²", SQUARE_METRE, None),
	("SVC-LAWN-LG", "Lawn mowing, 600 to 1,200 m²", SQUARE_METRE, None),
	("SVC-LAWN-XL", "Lawn mowing, over 1,200 m²", SQUARE_METRE, None),
	("SVC-PAVE", "Hard surface blowing", SQUARE_METRE, None),
	("SVC-BEDS", "Garden bed turning and weeding", SQUARE_METRE, None),
	("SVC-EDGE", "Hedge and brush trim", SQUARE_METRE, "Offer Add-ons"),
	("MAT-WASTE", "Green waste up to 200 kg a visit", "Nos", None),
	("SVC-GREENCARE-SM", "GreenCare: fertiliser and aeration", "Nos", None),
	("SVC-GREENCARE-MED", "GreenCare: fertiliser and aeration, medium lawn", "Nos", None),
	("SVC-GREENCARE-LG", "GreenCare: fertiliser and aeration, large lawn", "Nos", None),
	("SVC-WEED-PAVE", "Free pavement weed control in winter", "Nos", None),
	("SVC-FERT-LAWN", "Free lawn fertilisation before spring", "Nos", None),
	("SVC-POOP", "Poop scoop (dog waste)", "Nos", "Offer Add-ons"),
	("SVC-POOL", "Pool care", "Nos", "Offer Add-ons"),
	("SVC-CLEANUP", "Once-off clean-up", "Nos", "Offer Add-ons"),
]
LAWN = ["SVC-LAWN-SM", "SVC-LAWN-MED", "SVC-LAWN-LG", "SVC-LAWN-XL"]
GREENCARE = ["SVC-GREENCARE-SM", "SVC-GREENCARE-MED", "SVC-GREENCARE-LG"]
ESSENTIAL = [*LAWN, "SVC-PAVE", "MAT-WASTE"]
STANDARD = [*ESSENTIAL, "SVC-BEDS"]
PACKAGES = [
	("PKG-ESSENTIAL", "Essential", "Mow, edge, blow the hard surfaces and take the green waste.", ESSENTIAL),
	("PKG-STANDARD", "Standard", "Essential, plus turning and weeding your garden beds.", STANDARD),
	(
		"PKG-PREMIUM",
		"Premium",
		"Standard, plus GreenCare feeding and aeration, and the free weed control and fertilising.",
		[*STANDARD, *GREENCARE, "SVC-WEED-PAVE", "SVC-FERT-LAWN"],
	),
]
# item, measure, from m², to m², rate, flat monthly. VAT exclusive, rand (the notes, section 6)
RATES = [
	("SVC-LAWN-SM", "Lawn", 0, 200, 0.80, 0),
	("SVC-LAWN-MED", "Lawn", 200, 600, 0.55, 0),
	("SVC-LAWN-LG", "Lawn", 600, 1200, 0.40, 0),
	("SVC-LAWN-XL", "Lawn", 1200, 0, 0.30, 0),
	("SVC-PAVE", "Paving", 0, 0, 0.10, 0),
	("SVC-BEDS", "Garden beds", 0, 0, 0.55, 0),
	("SVC-EDGE", "Hedge", 0, 0, 1.20, 0),
	("SVC-GREENCARE-SM", "Lawn", 0, 200, 180, 1),
	("SVC-GREENCARE-MED", "Lawn", 200, 600, 330, 1),
	("SVC-GREENCARE-LG", "Lawn", 600, 1200, 540, 1),
]
CALL_OUT_MINIMUM = 250


def seed() -> None:
	for group in ("Offer Packages", "Offer Add-ons"):
		make_item_group(group)
	for code, name, unit, group in ITEMS:
		make_item(code, name, unit, group or SERVICES)
	for weight, (code, name, tagline, children) in enumerate(PACKAGES, start=1):
		make_item(code, name, "Nos", "Offer Packages", tagline, weight)
		make_bundle(code, children)
	seed_settings()


def make_item_group(name: str) -> None:
	if not frappe.db.exists("Item Group", name):
		frappe.get_doc(
			{"doctype": "Item Group", "item_group_name": name, "parent_item_group": SERVICES}
		).insert()


def make_item(code, name, unit, group, description="", weightage=0) -> None:
	if frappe.db.exists("Item", code):
		if weightage and not frappe.db.get_value("Item", code, "idx"):
			frappe.db.set_value("Item", code, "idx", weightage, update_modified=False)
		return
	frappe.get_doc(
		{
			"doctype": "Item",
			"item_code": code,
			"item_name": name,
			"item_group": group,
			"stock_uom": unit,
			"is_stock_item": 0,
			"description": description,
			"idx": weightage,
		}
	).insert()


def make_bundle(code: str, children: list[str]) -> None:
	if frappe.db.exists("Product Bundle", code):
		return
	bundle = frappe.get_doc({"doctype": "Product Bundle", "new_item_code": code})
	for child in children:
		bundle.append("items", {"item_code": child, "qty": 1})
	bundle.insert()


def seed_settings() -> None:
	"""Rates only fill an empty table, and the method only moves off the unset default."""
	settings = frappe.get_doc(SETTINGS)
	if not settings.area_rates:
		for item, measure, from_area, to_area, rate, is_flat in RATES:
			settings.append(
				"area_rates",
				{
					"item": item,
					"measure": measure,
					"from_area": from_area,
					"to_area": to_area,
					"rate": rate,
					"is_flat_monthly_price": is_flat,
				},
			)
	for field in ("weekly_minimum_per_visit", "fortnightly_minimum_per_visit"):
		if not settings.get(field):
			settings.set(field, CALL_OUT_MINIMUM)
	if settings.pricing_method == "Per m²" and not settings.weekly_rate_per_square_metre:
		settings.pricing_method = "Sliced per m²"
	settings.save(ignore_permissions=True)
