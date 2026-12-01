"""The items, packages and sliced rates of the offer flow, from the business notes (spec 025). Safe to run twice:
each record is made only when missing, and an edit by staff is never overwritten."""

import frappe

from portal.services import offers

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
	("SRV-PAVE-WEED", "Pavement Weed Control", "Nos", None),
	("BEN-BIRTHDAY", "50% off the fee of your birthday month, after 6 months with us", "Nos", None),
	(
		"BEN-LOYALTY-LABOUR",
		"Free labour for over-seeding, lawn dressing and mulching when you buy the materials from Evergro",
		"Nos",
		None,
	),
	("SRV-POOP-SCOOP-ADDON", "Weekly Dog Poop Scoop - Monthly Add-On", "Nos", "Offer Add-ons"),
	("SRV-POOL-SKIM-ADDON", "Weekly Pool Surface Skim - Monthly Add-On", "Nos", "Offer Add-ons"),
	("SRV-BUNDLE-POOP-POOL-ADDON", "Poop Scoop and Pool Skim - Monthly Add-On", "Nos", "Offer Add-ons"),
	("SRV-PAVE-WEED-ADDON", "Pavement Weed Control - Monthly Add-On", "Nos", "Offer Add-ons"),
	("SRV-CLEANUP", "Standard Yard Clean Up", "Nos", "Offer Add-ons"),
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
		[
			*STANDARD,
			*GREENCARE,
			"BEN-BIRTHDAY",
			"BEN-LOYALTY-LABOUR",
		],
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
# Prices already on production (read 2026-12-02): rand a month, once-off for the clean-up. Pool and poop prices were
# thought unknown; production has them. Made only when the item has no price, so staff edits stay
ADD_ON_PRICES = {
	"SRV-POOP-SCOOP-ADDON": 250,
	"SRV-POOL-SKIM-ADDON": 250,
	"SRV-BUNDLE-POOP-POOL-ADDON": 400,
	"SRV-PAVE-WEED-ADDON": 60,
	"SRV-CLEANUP": 650,
}


SPRING_NAME = "Spring special"
# question key, question, why, [answer key, label, hint, effect, value]
SPRING_QUESTIONS = [
	(
		"goal",
		"What do you want most?",
		"It tells us which package fits you.",
		[
			("tidy", "A tidy lawn", "Mowed, edged and blown clean", "Suggest package", "PKG-ESSENTIAL"),
			(
				"beds",
				"A tidy lawn and neat beds",
				"Plus turning and weeding",
				"Suggest package",
				"PKG-STANDARD",
			),
			(
				"green",
				"A thick green lawn all year",
				"Plus feeding and aeration",
				"Suggest package",
				"PKG-PREMIUM",
			),
		],
	),
	(
		"frequency",
		"How often should we come?",
		"Weekly keeps grass short and strong. Fortnightly costs less a month.",
		[
			("weekly", "Every week", "4 visits a month", "Set frequency", "Weekly"),
			("fortnightly", "Every two weeks", "2 visits a month", "Set frequency", "Fortnightly"),
		],
	),
	(
		"beds",
		"Do you have garden beds we should look after?",
		"Beds are priced by their size, so we ask you to draw them.",
		[
			("yes", "Yes", "You draw them on the map", "Ask to measure", "beds"),
			("no", "No", "", "Nothing", ""),
		],
	),
	(
		"paving",
		"Do you have paving or a driveway to blow clean?",
		"Hard surfaces are priced by their size, so we ask you to draw them.",
		[
			("yes", "Yes", "You draw them on the map", "Ask to measure", "paving"),
			("no", "No", "", "Nothing", ""),
		],
	),
	(
		"dog",
		"Do you have a dog?",
		"We can scoop the poop before we mow.",
		[("yes", "Yes", "", "Add add-on", "SRV-POOP-SCOOP-ADDON"), ("no", "No", "", "Nothing", "")],
	),
	(
		"pool",
		"Do you have a pool?",
		"We can look after it on the same day.",
		[("yes", "Yes", "", "Add add-on", "SRV-POOL-SKIM-ADDON"), ("no", "No", "", "Nothing", "")],
	),
]
SPRING_DEALS = [
	{
		"deal_type": "Free add-on",
		"label": "GreenCare free for your first month",
		"item": "SVC-GREENCARE-SM",
		"requires_answer": "goal:green",
	}
]


def seed() -> None:
	for group in ("Offer Packages", "Offer Add-ons"):
		make_item_group(group)
	for code, name, unit, group in ITEMS:
		make_item(code, name, unit, group or SERVICES)
	for weight, (code, name, tagline, children) in enumerate(PACKAGES, start=1):
		make_item(code, name, "Nos", "Offer Packages", tagline, weight)
		make_bundle(code, children)
	seed_settings()
	seed_add_on_prices()
	seed_spring_special()


def make_item_group(name: str) -> None:
	if not frappe.db.exists("Item Group", name):
		frappe.get_doc(
			{"doctype": "Item Group", "item_group_name": name, "parent_item_group": SERVICES}
		).insert()


def make_item(code, name, unit, group, description="", weightage=0) -> None:
	if frappe.db.exists("Item", code):
		if code.startswith("BEN-"):
			frappe.db.set_value("Item", code, "item_name", name, update_modified=False)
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


# Children an earlier seed put in a package and the owner's benefit list replaced (2026-12-02)
RETIRED_CHILDREN = (
	"SVC-FERT-LAWN",
	"SVC-WEED-PAVE",
	"SRV-PAVE-WEED",
	"BEN-WEED-WINTER",
	"BEN-FERT-SPRING",
	"BEN-PRIVILEGE",
	"BEN-FIFTH-WEEK",
)


def make_bundle(code: str, children: list[str]) -> None:
	"""Makes the bundle, or on a second run adds the children it lacks and drops the retired ones."""
	if not frappe.db.exists("Product Bundle", code):
		frappe.get_doc({"doctype": "Product Bundle", "new_item_code": code}).insert()
	bundle = frappe.get_doc("Product Bundle", code)
	have = {row.item_code for row in bundle.items}
	retired = [
		row for row in bundle.items if row.item_code in RETIRED_CHILDREN and row.item_code not in children
	]
	missing = [child for child in children if child not in have]
	if not retired and not missing:
		return
	for row in retired:
		bundle.remove(row)
	for child in missing:
		bundle.append("items", {"item_code": child, "qty": 1})
	bundle.save()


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


def seed_spring_special() -> None:
	"""The questions and deal of the Spring special, only while the campaign has none."""
	seed_questions(SPRING_NAME, SPRING_DEALS)
	seed_standard_prices()


def seed_standard_prices() -> None:
	"""The neutral flow of the ended-offer page: the Spring questions and no deals. It is made once (spec 025)."""
	if not frappe.db.exists("Campaign", {"campaign_name": offers.STANDARD_NAME}):
		frappe.get_doc(
			{
				"doctype": "Campaign",
				"campaign_name": offers.STANDARD_NAME,
				"naming_series": "SAL-CAM-.YYYY.-",
				"custom_headline": "Your lawn, priced",
				"custom_call_to_action": "Get my price",
			}
		).insert(ignore_permissions=True)
	seed_questions(offers.STANDARD_NAME, [])


def seed_questions(campaign_name: str, deals: list[dict]) -> None:
	name = frappe.db.get_value("Campaign", {"campaign_name": campaign_name}, "name")
	if not name:
		return
	campaign = frappe.get_doc("Campaign", name)
	if campaign.custom_questions or campaign.custom_deals:
		return
	for key, question, why, answers in SPRING_QUESTIONS:
		for answer_key, label, hint, effect, value in answers:
			campaign.append(
				"custom_questions",
				{
					"question_key": key,
					"question": question,
					"why": why,
					"answer_key": answer_key,
					"answer_label": label,
					"answer_hint": hint,
					"effect": effect,
					"effect_value": value,
				},
			)
	for deal in deals:
		campaign.append("custom_deals", deal)
	campaign.save(ignore_permissions=True)


def seed_add_on_prices() -> None:
	for code, price in ADD_ON_PRICES.items():
		if frappe.db.exists("Item Price", {"item_code": code, "price_list": "Standard Selling"}):
			continue
		frappe.get_doc(
			{
				"doctype": "Item Price",
				"item_code": code,
				"price_list": "Standard Selling",
				"price_list_rate": price,
				"currency": "ZAR",
			}
		).insert()
