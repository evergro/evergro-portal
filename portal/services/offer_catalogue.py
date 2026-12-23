"""The items, packages and sliced rates of the offer flow, from the business notes (spec 025). Safe to run twice:
each record is made only when missing, and an edit by staff is never overwritten."""

import frappe

from portal.services import area_rates, offer_questions, offers, pricing

SETTINGS = "Evergro Portal Settings"
SERVICES = "Services"
# Production's group for the weekly yard maintenance items; the referral discount covers this group (spec 032 Decision 7)
MAINTENANCE = "Maintenance Services"
SQUARE_METRE = "Square Meter"

HARD_SURFACE_WEEDS = "BEN-HARD-SURFACE-WEED"
# The work the packages now include, so the offer no longer lists it (spec 060 Decision 14). The Items stay enabled: ERPNext
# refuses to invoice a disabled Item, and existing subscriptions still bill these two
RETIRED_ADD_ONS = ("SRV-PAVE-WEED-ADDON", "SVC-EDGE")
# code, name, unit, group (None: Services). The standard visit is in Maintenance Services, so referrals discount it
ITEMS = [
	("SVC-LAWN-SM", "Lawn mowing, first 200 m²", SQUARE_METRE, MAINTENANCE),
	("SVC-LAWN-MED", "Lawn mowing, 200 to 600 m²", SQUARE_METRE, MAINTENANCE),
	("SVC-LAWN-LG", "Lawn mowing, 600 to 1,200 m²", SQUARE_METRE, MAINTENANCE),
	("SVC-LAWN-XL", "Lawn mowing, over 1,200 m²", SQUARE_METRE, MAINTENANCE),
	("SVC-PAVE", "Hard surface blowing", SQUARE_METRE, MAINTENANCE),
	("SVC-BEDS", "Garden bed turning and weeding", SQUARE_METRE, None),
	("SVC-EDGE", "Hedge and brush trim", SQUARE_METRE, "Offer Add-ons"),
	("MAT-WASTE", "Green waste up to 200 kg a visit", "Nos", MAINTENANCE),
	("SVC-GREENCARE-SM", "GreenCare: fertilization and lawn weed control", "Nos", None),
	("SVC-GREENCARE-MED", "GreenCare: fertilization and lawn weed control, medium lawn", "Nos", None),
	("SVC-GREENCARE-LG", "GreenCare: fertilization and lawn weed control, large lawn", "Nos", None),
	(HARD_SURFACE_WEEDS, "Hard surface weed control", "Nos", None),
	("SRV-PAVE-WEED", "Pavement Weed Control", "Nos", None),
	("BEN-BIRTHDAY", "50% off the fee of your birthday month, after 6 months with us", "Nos", None),
	(
		"BEN-LOYALTY-LABOUR",
		"Free labour for over-seeding, lawn dressing and mulching when you buy the materials from Evergro",
		"Nos",
		None,
	),
	("SRV-POOP-SCOOP-ADDON", "Weekly Dog Poop Scoop - Monthly Add-On", pricing.MONTH, "Offer Add-ons"),
	("SRV-POOL-SKIM-ADDON", "Weekly Pool Surface Skim - Monthly Add-On", pricing.MONTH, "Offer Add-ons"),
	(
		"SRV-BUNDLE-POOP-POOL-ADDON",
		"Poop Scoop and Pool Skim - Monthly Add-On",
		pricing.MONTH,
		"Offer Add-ons",
	),
	("SRV-PAVE-WEED-ADDON", "Pavement Weed Control - Monthly Add-On", pricing.MONTH, "Offer Add-ons"),
	("SRV-CLEANUP", "Standard Yard Clean Up", "Nos", "Offer Add-ons"),
	("CHG-CALLOUT", "Minimum call-out top-up", "Nos", None),
]
# A monthly add-on's unit is Month, so its price reads as a month's price; the clean-up stays Nos, a once-off price
MONTHLY_ADD_ONS = [code for code, _name, unit, _group in ITEMS if unit == pricing.MONTH]
LAWN = ["SVC-LAWN-SM", "SVC-LAWN-MED", "SVC-LAWN-LG", "SVC-LAWN-XL"]
GREENCARE = ["SVC-GREENCARE-SM", "SVC-GREENCARE-MED", "SVC-GREENCARE-LG"]
ESSENTIAL = [*LAWN, "SVC-PAVE", "MAT-WASTE"]
STANDARD = [*ESSENTIAL, "SVC-BEDS", HARD_SURFACE_WEEDS]
# The order a package lists its work: the visit, the extra work, the monthly GreenCare, then the perks
WORK_ORDER = [*STANDARD, *GREENCARE, "BEN-BIRTHDAY", "BEN-LOYALTY-LABOUR"]
# The owner dropped the free weed control and fertilising (spec 025, 2026-12-02); Premium's benefits are its own two
OLD_PREMIUM_DESCRIPTION = (
	"Standard, plus GreenCare feeding and aeration, and the free weed control and fertilising."
)
PREMIUM_DESCRIPTION = "Standard, plus fertilization and lawn weed control, a birthday-month discount and free labour when you buy materials."
OLD_PREMIUM_DESCRIPTION_2 = "Standard, plus GreenCare feeding and aeration, a birthday-month discount and free labour when you buy materials."
STANDARD_DESCRIPTION = "Essential, plus flower bed maintenance and hard surface weed control."
OLD_STANDARD_DESCRIPTION = "Essential, plus turning and weeding your garden beds."
PACKAGES = [
	("PKG-ESSENTIAL", "Essential", "Mow, edge, blow the hard surfaces and take the green waste.", ESSENTIAL),
	("PKG-STANDARD", "Standard", STANDARD_DESCRIPTION, STANDARD),
	(
		"PKG-PREMIUM",
		"Premium",
		PREMIUM_DESCRIPTION,
		[
			*STANDARD,
			*GREENCARE,
			"BEN-BIRTHDAY",
			"BEN-LOYALTY-LABOUR",
		],
	),
]
# item, measure, from m², to m², rate, flat monthly. Rand; no VAT is added, Evergro is not VAT registered (the notes, section 6)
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
# R100 a visit, weekly and fortnightly (owner, 2026-12-03, spec 041; was R250)
CALL_OUT_MINIMUM = 100
# The top-up to the minimum call-out is a line of whole cents, since a subscription's quantity is a whole number
# (spec 028 Decision 8): a R169.20 top-up a visit is 16,920 units a visit at R0.01
CALL_OUT_ITEM = "CHG-CALLOUT"
CALL_OUT_UNIT_PRICE = 0.01
# What we do, in plain words, under each add-on on the plan and the quote (spec 060 Decision 15). Set only where the
# Item has no description of its own, so an edit in Desk stays
ADD_ON_DESCRIPTIONS = {
	"SRV-POOP-SCOOP-ADDON": "We walk the yard and scoop the dog mess before we mow, bag it and take it away. It covers up to 2 dogs.",
	"SRV-POOL-SKIM-ADDON": "We skim the pool surface every week to lift out leaves, grass clippings and other floating dirt. You supply the pool net.",
	"SRV-BUNDLE-POOP-POOL-ADDON": "Both jobs on the same visit: we scoop the dog mess before we mow, and skim the pool surface clean.",
	"SRV-CLEANUP": "A once-off tidy before the weekly visits start: general clean-up, weeds pulled from beds and paving, and overgrown plants cut back.",
}
# Prices already on production (read 2026-12-02): rand a month, once-off for the clean-up. Pool and poop prices were
# thought unknown; production has them. Made only when the item has no price, so staff edits stay
ADD_ON_PRICES = {
	"SRV-POOP-SCOOP-ADDON": 250,
	"SRV-POOL-SKIM-ADDON": 250,
	"SRV-BUNDLE-POOP-POOL-ADDON": 400,
	# Per m² of paving, a month (spec 045): production's R0.58 per Square Meter
	"SRV-PAVE-WEED-ADDON": 0.58,
	"SRV-CLEANUP": 650,
}


SPRING_NAME = "Spring special"
SPRING_DEALS = [
	{
		"deal_type": "Free add-on",
		"label": "GreenCare free for your first month",
		"item": "SVC-GREENCARE-SM",
		"requires_answer": "goal:green",
	}
]


def seed() -> None:
	for group in ("Offer Packages", "Offer Add-ons", MAINTENANCE):
		make_item_group(group)
	make_uom(pricing.MONTH)
	set_monthly_units()
	for code, name, unit, group in ITEMS:
		make_item(code, name, unit, group or SERVICES, ADD_ON_DESCRIPTIONS.get(code, ""))
	move_existing_add_ons()
	for weight, (code, name, tagline, children) in enumerate(PACKAGES, start=1):
		make_item(code, name, "Nos", "Offer Packages", tagline, weight)
		make_bundle(code, children)
	make_price_list()
	move_table_rates_to_item_prices()
	seed_item_prices()
	seed_settings()
	seed_add_on_prices()
	make_item_price(CALL_OUT_ITEM, CALL_OUT_UNIT_PRICE)
	seed_spring_special()


def make_uom(name: str) -> None:
	if not frappe.db.exists("UOM", name):
		frappe.get_doc({"doctype": "UOM", "uom_name": name, "must_be_whole_number": 1}).insert()


# Where an item has been sold; such an item keeps its unit, and the office changes it by hand (spec 038)
SALES_ROWS = ("Quotation Item", "Sales Order Item", "Sales Invoice Item")


def set_monthly_units() -> None:
	"""An earlier seed made the monthly add-ons in Nos. One never sold moves to Month, with its prices in Nos."""
	for code in MONTHLY_ADD_ONS:
		unit = frappe.db.get_value("Item", code, "stock_uom")
		if not unit or unit == pricing.MONTH or has_sales(code):
			continue
		# Prices first: ERPNext refuses to drop a unit an Item Price still uses
		for price in frappe.get_all("Item Price", filters={"item_code": code, "uom": unit}, pluck="name"):
			frappe.db.set_value("Item Price", price, "uom", pricing.MONTH)
		item = frappe.get_doc("Item", code)
		item.stock_uom = pricing.MONTH
		item.set("uoms", [])
		item.save()


def has_sales(code: str) -> bool:
	return any(frappe.db.exists(doctype, {"item_code": code}) for doctype in SALES_ROWS) or bool(
		frappe.db.exists("Subscription Plan", {"item": code})
	)


def move_standard_visit_items() -> None:
	"""The mow, edge, blow and green waste items into Maintenance Services, only while they are still in Services, so
	an item staff moved stays where they put it. The referral group is set when staff left it empty (spec 032)."""
	make_item_group(MAINTENANCE)
	for code in ESSENTIAL:
		if frappe.db.get_value("Item", code, "item_group") == SERVICES:
			frappe.db.set_value("Item", code, "item_group", MAINTENANCE)
	if not frappe.db.get_single_value(SETTINGS, "referral_item_group"):
		frappe.db.set_single_value(SETTINGS, "referral_item_group", MAINTENANCE)


ADD_ONS_GROUP = "Offer Add-ons"


def move_existing_add_ons() -> None:
	"""Production already sells the add-ons from other groups, which carry its income accounts (Maintenance Services
	4111, Once-Off Services 4112). Each add-on keeps that account as its own item default, then joins Offer Add-ons,
	so the offer can list it and the books do not change (go-live of 2026-12-04)."""
	for code, _name, _unit, group in ITEMS:
		old_group = frappe.db.get_value("Item", code, "item_group")
		if group != ADD_ONS_GROUP or not old_group or old_group == ADD_ONS_GROUP:
			continue
		item = frappe.get_doc("Item", code)
		for default in get_group_defaults(old_group):
			row = next((d for d in item.item_defaults if d.company == default.company), None)
			if row is None:
				row = item.append("item_defaults", {"company": default.company})
			row.income_account = row.income_account or default.income_account
			row.selling_cost_center = row.selling_cost_center or default.selling_cost_center
		item.item_group = ADD_ONS_GROUP
		item.save()


def get_group_defaults(group: str) -> list:
	return frappe.get_all(
		"Item Default",
		filters={"parenttype": "Item Group", "parent": group},
		fields=["company", "income_account", "selling_cost_center"],
	)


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
		# a Product Bundle cannot be saved without items, so a new one is made with them
		items = [{"item_code": child, "qty": 1} for child in children]
		frappe.get_doc({"doctype": "Product Bundle", "new_item_code": code, "items": items}).insert()
		return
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


def make_price_list() -> None:
	"""The selling list the offers use. It exists on a site that sells already; a fresh site gets it here."""
	if not frappe.db.exists("Price List", area_rates.PRICE_LIST):
		frappe.get_doc(
			{
				"doctype": "Price List",
				"price_list_name": area_rates.PRICE_LIST,
				"currency": "ZAR",
				"selling": 1,
				"enabled": 1,
			}
		).insert(ignore_permissions=True)


def seed_item_prices() -> None:
	"""The notes' rates as Item Prices. An item that has any Item Price in the list is never touched, so a rate staff
	changed, or a dated increase, is safe."""
	for item, _measure, _from_area, _to_area, rate, _is_flat in RATES:
		make_item_price(item, rate)


def make_item_price(item: str, rate: float) -> None:
	if frappe.db.exists("Item Price", {"item_code": item, "price_list": area_rates.PRICE_LIST}):
		return
	frappe.get_doc(
		{
			"doctype": "Item Price",
			"item_code": item,
			"price_list": area_rates.PRICE_LIST,
			"price_list_rate": rate,
			"currency": "ZAR",
			"selling": 1,
		}
	).insert(ignore_permissions=True)


def move_table_rates_to_item_prices() -> None:
	"""Rates that were typed in the settings table before spec 025 moved the money to the Price List. The old column is
	still in the database after the doctype lost the field. Item Prices that exist are never overwritten."""
	if not frappe.db.has_column("Area Rate Slice", "rate"):
		return
	for item, rate in frappe.db.sql("select item, rate from `tabArea Rate Slice` where rate > 0"):
		make_item_price(item, rate)


def seed_settings() -> None:
	"""Slice limits only fill an empty table, and the method only moves off the unset default."""
	settings = frappe.get_doc(SETTINGS)
	if not settings.area_rates:
		for item, measure, from_area, to_area, _rate, is_flat in RATES:
			settings.append(
				"area_rates",
				{
					"item": item,
					"measure": measure,
					"from_area": from_area,
					"to_area": to_area,
					"is_flat_monthly_price": is_flat,
				},
			)
	for frequency, field in area_rates.MINIMUM_FIELDS.items():
		if not settings.get(field) and not area_rates.get_minimum_visit(frequency):
			settings.set(field, CALL_OUT_MINIMUM)
	if settings.pricing_method == "Per m²" and not settings.weekly_rate_per_square_metre:
		settings.pricing_method = "Sliced per m²"
	settings.save(ignore_permissions=True)


def seed_spring_special() -> None:
	"""The questions and deal of the Spring special, only while the campaign has none."""
	offer_questions.seed_questions(SPRING_NAME, SPRING_DEALS)
	seed_terms(SPRING_NAME)
	seed_standard_prices()


STANDARD_HEADLINE = "Your lawn, priced"
STANDARD_TEXT = "Looked after every week on one simple monthly price. Measure your lawn on the map and see your price in a minute."


def seed_standard_prices() -> None:
	"""The standard page of the business, where every ended or unknown offer address lands (spec 025). Staff own its
	text, image and terms in Desk, so a run only fills what is empty."""
	if not frappe.db.exists("Campaign", {"campaign_name": offers.STANDARD_NAME}):
		frappe.get_doc(
			{
				"doctype": "Campaign",
				"campaign_name": offers.STANDARD_NAME,
				"naming_series": "SAL-CAM-.YYYY.-",
				"custom_call_to_action": "Get my price",
			}
		).insert(ignore_permissions=True)
	name = frappe.db.get_value("Campaign", {"campaign_name": offers.STANDARD_NAME}, "name")
	for field, value in (
		("custom_headline", STANDARD_HEADLINE),
		("custom_offer_text", STANDARD_TEXT),
		("custom_terms", STANDARD_TERMS.strip()),
	):
		if not frappe.db.get_value("Campaign", name, field):
			frappe.db.set_value("Campaign", name, field, value)
	offer_questions.seed_questions(offers.STANDARD_NAME, [])


def add_square_metre_unit(code: str) -> None:
	"""ERPNext takes an Item Price only in a unit the item lists. An area add-on stays in Month and is priced per m²
	(spec 045): one m² of it is one unit of its quantity, so the factor is 1, as production has it."""
	item = frappe.get_doc("Item", code)
	if any(row.uom == SQUARE_METRE for row in item.uoms):
		return
	item.append("uoms", {"uom": SQUARE_METRE, "conversion_factor": 1})
	item.save(ignore_permissions=True)


def seed_add_on_prices() -> None:
	for code in pricing.AREA_ADD_ONS:
		if frappe.db.exists("Item", code):
			add_square_metre_unit(code)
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
				"uom": pricing.SQUARE_METRE if code in pricing.AREA_ADD_ONS else None,
			}
		).insert()


# The due-date sentence of the first seed, before billing days (spec 029 Decision 11)
OLD_DUE_SENTENCE = "The invoice is due on the 1st of the month."
DUE_SENTENCE = "Your invoice is due on your billing day each month: the same day of the month as your first visit, which you can change in the portal."

# DRAFT for lawyer review (build order item 17g). Plain English, from the notes' SLA; edited by staff in Desk.
SEEDED_SPRING_TERMS = """
<h3>Who this offer is for</h3>
<p>This offer is for new clients who sign up through this page. Your first cut is free unless the lawn needs a clean-up first. The offer runs between the start and end dates shown on the offer page.</p>
<h3>Prices</h3>
<p>All prices are in rand and do not include VAT, because Evergro is not VAT registered. The minimum call-out is R100 a visit. A complexity surcharge of 10% may apply to a property that is harder to work on, and we tell you before we add it.</p>
<h3>Premium benefits</h3>
<p>After 6 consecutive months of active service, Premium members get 50% off the fee of their birthday month. Premium members get free labour for over-seeding, lawn dressing and mulching when they buy the materials from Evergro. All benefits end if you cancel or transfer your service.</p>
<h3>Paying</h3>
<p>You pay monthly in advance. Your invoice is due on your billing day each month: the same day of the month as your first visit, which you can change in the portal. We keep a card on file and, with your consent, charge it automatically on the due date. An invoice that is 14 days overdue carries a 10% late fee, and we pause service when it is 14 days overdue.</p>
<h3>Access and changing visits</h3>
<p>If our team cannot get in, that visit is forfeited and not refunded. If you want us to come back the same week, a R150 rescheduling fee is paid first. You can ask to move a visit with one week's notice, subject to availability.</p>
<h3>Cancelling</h3>
<p>Give us 4 weeks' written notice to cancel.</p>
<h3>Your details</h3>
<p>We use your details only to give you a price and to contact you about this offer and your service, as the Protection of Personal Information Act requires. You can ask us to see or delete them at any time.</p>
"""


def seed_terms(campaign_name: str) -> None:
	name = frappe.db.get_value("Campaign", {"campaign_name": campaign_name}, "name")
	if name and not frappe.db.get_value("Campaign", name, "custom_terms"):
		frappe.db.set_value("Campaign", name, "custom_terms", SPRING_TERMS.strip())


# DRAFT for lawyer review (build order item 17g). The business's general terms, with no promotion rules.
SEEDED_STANDARD_TERMS = """
<h3>About these terms</h3>
<p>These are the terms for lawn and garden care from Evergro Landscapers. A special offer may add to them, and its own terms say so.</p>
<h3>Prices</h3>
<p>All prices are in rand and do not include VAT, because Evergro is not VAT registered. The minimum call-out is R100 a visit. A complexity surcharge of 10% may apply to a property that is harder to work on, and we tell you before we add it. Your price comes from the size of your lawn, paving and beds that you draw or we measure.</p>
<h3>Paying</h3>
<p>You pay monthly in advance. Your invoice is due on your billing day each month: the same day of the month as your first visit, which you can change in the portal. We keep a card on file and, with your consent, charge it automatically on the due date. An invoice that is 14 days overdue carries a 10% late fee, and we pause service when it is 14 days overdue.</p>
<h3>Access and changing visits</h3>
<p>If our team cannot get in, that visit is forfeited and not refunded. If you want us to come back the same week, a R150 rescheduling fee is paid first. You can ask to move a visit with one week's notice, subject to availability.</p>
<h3>Cancelling</h3>
<p>Give us 4 weeks' written notice to cancel. Benefits that come with a package end if you cancel or transfer your service.</p>
<h3>Your details</h3>
<p>We use your details only to give you a price and to contact you about your service, as the Protection of Personal Information Act requires. You can ask us to see or delete them at any time.</p>
"""

# The owner approved these clauses on 2026-12-04 and they are on production (spec 045). Production removed the old move
# sentence and added them after each Campaign's terms, so a new site's seeded terms are built the same way.
OLD_MOVE_SENTENCE = " You can ask to move a visit with one week's notice, subject to availability."
SERVICE_TERMS_MARKER = "<!-- evergro-terms-2026-12-04 -->"
SERVICE_CLAUSES = [
	(
		"Saving a card",
		"To save your card we ask Paystack to take R1 from it. This checks that the card works. We take the R1 off your next invoice.",
	),
	(
		"Paying at sign-up",
		"When you sign up you choose how to pay: on the day of your first visit, now for your first month, or now for a whole year. A year paid upfront costs 12 months less 10%. Your billing day stays the day of the month of your first visit.",
	),
	(
		"Paying for a year and cancelling",
		"If you paid for a year and cancel, we refund the months after your notice period ends, at the monthly price without the yearly discount, less any offer you received. We refund within 14 days.",
	),
	(
		"Skipping a visit",
		"You can skip a visit in the portal any time before it starts. The crew will not come and your monthly price does not change.",
	),
	(
		"Moving a visit",
		"You can ask in the portal to move a visit up to 48 hours before it starts, to a weekday within the next 14 days. We confirm or decline the request. Until we confirm, the visit stays on its day.",
	),
	(
		"When we change your visit day",
		"We plan visits by area. If we need to move your regular visit day, we email you at least 7 days before the change. Visits before that date stay as they are.",
	),
	(
		"Weather",
		"If rain or unsafe weather stops a visit, we come back within 3 working days where we can. If we cannot, the visit is credited on your next invoice.",
	),
	(
		"Price changes",
		"We may change our prices. We tell you at least 30 days before a new price applies to your plan. You may cancel before it starts.",
	),
	(
		"Late payment",
		"We send a reminder 3, 7 and 14 days after the due date. On the 14th day a late fee of 10% of the invoice is added. If an invoice is 14 days overdue we pause your visits until it is paid. Paused visits are not refunded.",
	),
	(
		"Cancelling",
		"To cancel, tell us in writing (email or WhatsApp) 4 weeks before. You pay for visits until the notice ends. Package benefits end when you cancel or transfer your service.",
	),
	(
		"Premium benefits",
		"After 6 months of active service in a row, Premium members get 50% off their fee in their birthday month. Premium members also get free labour for over-seeding, lawn dressing and mulching when they buy the materials from Evergro.",
	),
	(
		"Photos and location",
		"Our crew may take photos of your garden before and after a visit, and record their location on arrival, to show you the work and to plan routes. We keep them only for your service, and you can ask us to delete them.",
	),
]


def get_service_terms_html() -> str:
	parts = [SERVICE_TERMS_MARKER, "<h3>Your service</h3>"]
	parts += [f"<p><strong>{heading}.</strong> {text}</p>" for heading, text in SERVICE_CLAUSES]
	return "\n".join(parts)


def with_service_terms(terms: str) -> str:
	"""What production made of seeded terms on 2026-12-04: the old move sentence out, the approved clauses after."""
	return terms.strip().replace(OLD_MOVE_SENTENCE, "") + "\n" + get_service_terms_html()


SPRING_TERMS = with_service_terms(SEEDED_SPRING_TERMS)
STANDARD_TERMS = with_service_terms(SEEDED_STANDARD_TERMS)
