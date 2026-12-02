"""The items, packages and sliced rates of the offer flow, from the business notes (spec 025). Safe to run twice:
each record is made only when missing, and an edit by staff is never overwritten."""

import frappe

from portal.services import area_rates, offers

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
OLD_QUESTION_KEYS = {"goal", "frequency", "beds", "paving", "dog", "pool"}
NOTHING = ("Nothing", "")
# Discovery questions, one at a time, like a chat with the crew lead (owner, 2026-12-02). Each answer may carry a reply
# shown after it, a reason shown on the plan, and one effect. Staff edit all of it on the Campaign.
# key, line before, question, why we ask, [answer key, label, hint, reply, reason, (effect, value)]
SPRING_QUESTIONS = [
	(
		"goal",
		"Let's start with the fun part.",
		"What is your garden for?",
		"A lawn the kids play on wears differently from one you entertain on, so the plan follows the job it has to do.",
		[
			(
				"kids",
				"Kids and play",
				"Plenty of running about",
				"Lovely. We will keep it soft and tidy.",
				"Your garden is for family play, so we lean to Standard, which keeps the beds tidy too.",
				("Suggest package", "PKG-STANDARD"),
			),
			(
				"entertain",
				"Entertaining",
				"Friends, braais, parties",
				"Then it should always be ready for guests.",
				"You entertain, so we lean to Premium for a lawn that is always guest-ready.",
				("Suggest package", "PKG-PREMIUM"),
			),
			(
				"green",
				"A thick, green lawn",
				"The kind you notice from the street",
				"A good lawn is fed as well as cut.",
				"You want a thick green lawn, so Premium adds feeding and aeration.",
				("Suggest package", "PKG-PREMIUM"),
			),
			(
				"simple",
				"Just looking after it",
				"Neat, with no fuss",
				"Simple is good. We do the work and you do not think about it.",
				"",
				("Suggest package", "PKG-ESSENTIAL"),
			),
		],
	),
	(
		"today",
		"Now, how does it get looked after at the moment?",
		"Who looks after your garden today?",
		"Most people tell us the biggest cost of doing it yourself is time, and of a casual gardener is never knowing if they will arrive.",
		[
			(
				"self",
				"I do it myself",
				"",
				"Then you know the work. We give you your weekends back.",
				"",
				NOTHING,
			),
			(
				"gardener",
				"A gardener, when they come",
				"",
				"We are steady: the same crew on the same day each week.",
				"",
				NOTHING,
			),
			(
				"nobody",
				"Nobody, honestly",
				"",
				"No judgement. Many of our customers started right here.",
				"",
				NOTHING,
			),
		],
	),
	(
		"lastcut",
		"Thanks. A little about the lawn itself.",
		"When was it last properly cut?",
		"Grass should never lose more than a third of its height in one cut. A long gap needs a clean-up before the weekly rhythm starts.",
		[
			("recent", "In the last two weeks", "", "Good, so it is easy to keep up.", "", NOTHING),
			("month", "About a month ago", "", "Not too far gone.", "", NOTHING),
			(
				"long",
				"Longer than that",
				"We will tidy it first",
				"Noted. We will get it back on track first.",
				"It has been a while since the last cut, so we added a one-off yard clean-up to start fresh.",
				("Add add-on", "SRV-CLEANUP"),
			),
		],
	),
	(
		"bother",
		"What do you see when you look out of the window?",
		"What bothers you most about it?",
		"Weeds steal water and food from grass, and mowing alone spreads their seeds. What bothers you tells us what to fix first.",
		[
			(
				"weeds",
				"Weeds",
				"In the beds and along the paving",
				"Thank you. Weeds are the first thing we deal with.",
				"Weeds bother you, so we lean to Standard, which turns and weeds your beds.",
				("Suggest package", "PKG-STANDARD"),
			),
			(
				"patchy",
				"Patchy, tired grass",
				"Thin or yellow in places",
				"That is very fixable.",
				"Your lawn looks tired, so Premium adds feeding and aeration to bring it back.",
				("Suggest package", "PKG-PREMIUM"),
			),
			(
				"edges",
				"Untidy edges",
				"Where lawn meets beds and paving",
				"Sharp edges make the biggest difference.",
				"Untidy edges bother you, so Standard looks after the beds and borders too.",
				("Suggest package", "PKG-STANDARD"),
			),
			(
				"time",
				"Finding the time",
				"I would rather not think about it",
				"Then leave it with us.",
				"",
				("Suggest package", "PKG-ESSENTIAL"),
			),
		],
	),
	(
		"home",
		"Who is at home, besides you?",
		"Who shares the garden?",
		"Dogs and pools change what a visit needs. We would rather plan for them than find out on the day.",
		[
			(
				"dogs",
				"A dog or two",
				"We can scoop before we mow",
				"Dogs are welcome. We will scoop before we mow.",
				"You have a dog, so we added the weekly poop scoop.",
				("Add add-on", "SRV-POOP-SCOOP-ADDON"),
			),
			(
				"pool",
				"A pool",
				"We can skim it on the same day",
				"We will skim it on the same visit.",
				"You have a pool, so we added the weekly pool skim.",
				("Add add-on", "SRV-POOL-SKIM-ADDON"),
			),
			(
				"both",
				"Dogs and a pool",
				"Both on the same day",
				"A full house. We will do both on the same visit.",
				"You have dogs and a pool, so we added the poop scoop and pool skim together.",
				("Add add-on", "SRV-BUNDLE-POOP-POOL-ADDON"),
			),
			(
				"kids",
				"Kids, no pets or pool",
				"",
				"Good to know, we keep gear off the lawn when we leave.",
				"",
				NOTHING,
			),
			("none", "Just us", "", "Quiet and easy.", "", NOTHING),
		],
	),
	(
		"beds",
		"Now the details that decide your price.",
		"Do you have garden beds we should look after?",
		"Beds are priced by their size, so we ask you to draw them on the map.",
		[
			(
				"yes",
				"Yes",
				"You draw them on the map",
				"Good. You will draw them in a moment.",
				"",
				("Ask to measure", "beds"),
			),
			("no", "No", "", "Easy.", "", NOTHING),
		],
	),
	(
		"paving",
		"And the hard surfaces.",
		"Is there paving or a driveway to blow clean?",
		"Hard surfaces are priced by their size, so we ask you to draw them on the map.",
		[
			(
				"yes",
				"Yes",
				"You draw them on the map",
				"Good. You will draw them in a moment.",
				"",
				("Ask to measure", "paving"),
			),
			("no", "No", "", "Easy.", "", NOTHING),
		],
	),
	(
		"frequency",
		"Nearly there.",
		"How tidy do you like it between visits?",
		"Weekly keeps grass short and strong. Fortnightly costs less a month and suits a lawn that grows slowly.",
		[
			(
				"weekly",
				"Always sharp",
				"We come every week",
				"Weekly it is. That keeps the grass thick.",
				"Always sharp means every week.",
				("Set frequency", "Weekly"),
			),
			(
				"fortnightly",
				"A little growth is fine",
				"We come every two weeks",
				"Fortnightly then, which costs less a month.",
				"A little growth is fine, so we price every two weeks.",
				("Set frequency", "Fortnightly"),
			),
		],
	),
	(
		"access",
		"Last practical thing.",
		"How do we get in?",
		"Our crew cannot cut what they cannot reach. A locked gate or a dog outside is easy to plan for, a surprise is not.",
		[
			("open", "The gate is open", "", "Perfect.", "", NOTHING),
			(
				"code",
				"It is locked, I will share the code",
				"",
				"Thank you. We will ask for it after you sign up.",
				"",
				NOTHING,
			),
			("dog", "There is a dog outside", "", "We will be careful and keep the gate shut.", "", NOTHING),
			("home", "I will let you in", "", "Then we will agree a time with you.", "", NOTHING),
		],
	),
	(
		"wow",
		"One last thing, just for you.",
		"What would make you say wow?",
		"We would rather aim at the thing you notice than the thing we like to do.",
		[
			(
				"edges",
				"Razor-sharp edges",
				"",
				"Edges are our favourite part too.",
				"Sharp edges would wow you, so Standard looks after the borders.",
				("Suggest package", "PKG-STANDARD"),
			),
			(
				"lawn",
				"A thick, green lawn",
				"",
				"That is the goal.",
				"A thick green lawn would wow you, so Premium feeds it.",
				("Suggest package", "PKG-PREMIUM"),
			),
			(
				"beds",
				"Beds without a single weed",
				"",
				"We will go bed by bed.",
				"Weed-free beds would wow you, so Standard turns and weeds them.",
				("Suggest package", "PKG-STANDARD"),
			),
			(
				"done",
				"Coming home and finding it done",
				"",
				"That is the whole idea.",
				"",
				("Suggest package", "PKG-ESSENTIAL"),
			),
		],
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
	make_price_list()
	move_table_rates_to_item_prices()
	seed_item_prices()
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
	for field in ("weekly_minimum_per_visit", "fortnightly_minimum_per_visit"):
		if not settings.get(field):
			settings.set(field, CALL_OUT_MINIMUM)
	if settings.pricing_method == "Per m²" and not settings.weekly_rate_per_square_metre:
		settings.pricing_method = "Sliced per m²"
	settings.save(ignore_permissions=True)


def seed_spring_special() -> None:
	"""The questions and deal of the Spring special, only while the campaign has none."""
	seed_questions(SPRING_NAME, SPRING_DEALS)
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
	seed_questions(offers.STANDARD_NAME, [])


def seed_questions(campaign_name: str, deals: list[dict]) -> None:
	"""Only while the campaign has none, or still has the first six questions of the first version."""
	# a migrate on a new site made the Campaign fields in this same run, so read its fields again
	frappe.clear_cache(doctype="Campaign")
	name = frappe.db.get_value("Campaign", {"campaign_name": campaign_name}, "name")
	if not name:
		return
	campaign = frappe.get_doc("Campaign", name)
	keys = {row.question_key for row in campaign.custom_questions}
	if keys and keys != OLD_QUESTION_KEYS:
		return
	campaign.custom_questions = []
	for key, lead_in, question, why, answers in SPRING_QUESTIONS:
		for answer_key, label, hint, reply, reason, (effect, value) in answers:
			campaign.append(
				"custom_questions",
				{
					"question_key": key,
					"lead_in": lead_in,
					"question": question,
					"why": why,
					"answer_key": answer_key,
					"answer_label": label,
					"answer_hint": hint,
					"answer_reply": reply,
					"reason": reason,
					"effect": effect,
					"effect_value": value,
				},
			)
	for deal in deals if not campaign.custom_deals else []:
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


# DRAFT for lawyer review (build order item 17g). Plain English, from the notes' SLA; edited by staff in Desk.
SPRING_TERMS = """
<h3>Who this offer is for</h3>
<p>This offer is for new clients who sign up through this page. Your first cut is free unless the lawn needs a clean-up first. The offer runs between the start and end dates shown on the offer page.</p>
<h3>Prices</h3>
<p>All prices are in rand and do not include VAT, because Evergro is not VAT registered. The minimum call-out is R250 a visit. A complexity surcharge of 10% may apply to a property that is harder to work on, and we tell you before we add it.</p>
<h3>Premium benefits</h3>
<p>After 6 consecutive months of active service, Premium members get 50% off the fee of their birthday month. Premium members get free labour for over-seeding, lawn dressing and mulching when they buy the materials from Evergro. All benefits end if you cancel or transfer your service.</p>
<h3>Paying</h3>
<p>You pay monthly in advance. The invoice is due on the 1st of the month. We keep a card on file and, with your consent, charge it automatically on the due date. An invoice that is 14 days overdue carries a 10% late fee, and we pause service when it is 14 days overdue.</p>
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
STANDARD_TERMS = """
<h3>About these terms</h3>
<p>These are the terms for lawn and garden care from Evergro Landscapers. A special offer may add to them, and its own terms say so.</p>
<h3>Prices</h3>
<p>All prices are in rand and do not include VAT, because Evergro is not VAT registered. The minimum call-out is R250 a visit. A complexity surcharge of 10% may apply to a property that is harder to work on, and we tell you before we add it. Your price comes from the size of your lawn, paving and beds that you draw or we measure.</p>
<h3>Paying</h3>
<p>You pay monthly in advance. The invoice is due on the 1st of the month. We keep a card on file and, with your consent, charge it automatically on the due date. An invoice that is 14 days overdue carries a 10% late fee, and we pause service when it is 14 days overdue.</p>
<h3>Access and changing visits</h3>
<p>If our team cannot get in, that visit is forfeited and not refunded. If you want us to come back the same week, a R150 rescheduling fee is paid first. You can ask to move a visit with one week's notice, subject to availability.</p>
<h3>Cancelling</h3>
<p>Give us 4 weeks' written notice to cancel. Benefits that come with a package end if you cancel or transfer your service.</p>
<h3>Your details</h3>
<p>We use your details only to give you a price and to contact you about your service, as the Protection of Personal Information Act requires. You can ask us to see or delete them at any time.</p>
"""
