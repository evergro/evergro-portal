"""The seeded offer questions: a short conversation in which each answer says what it means (spec 026). Staff edit
all of it on the Campaign; the seed only fills a campaign that has none or still has an earlier seeded set."""

import frappe

NOTHING = ("Nothing", "")
# The keys of earlier seeded sets. A campaign with exactly one of them was never edited by staff, so it may be rewritten
FIRST_KEYS = {"goal", "frequency", "beds", "paving", "dog", "pool"}
ROUND_3_KEYS = {"goal", "today", "lastcut", "bother", "home", "beds", "paving", "frequency", "access", "wow"}
SEEDED_KEY_SETS = (FIRST_KEYS, ROUND_3_KEYS)

# key, line before, question, why we ask, [answer key, label, reply, reason on the plan, (effect, value)]
CONVERSATION = [
	(
		"goal",
		"Let's start with the fun part.",
		"What do you mostly use your yard for?",
		"A lawn the kids play on wears differently from one you entertain on, so the plan follows the job it has to do.",
		[
			("kids", "The kids play on it", "Lovely. We'll keep it soft and tidy for them.", "", NOTHING),
			(
				"entertain",
				"Having friends over",
				"Then it should always be ready for guests.",
				"You have friends over, so Premium keeps the lawn guest-ready.",
				("Suggest package", "PKG-PREMIUM"),
			),
			(
				"green",
				"A thick, green lawn",
				"A good lawn is fed as well as cut.",
				"You want a thick green lawn, so Premium feeds it and controls the weeds.",
				("Suggest package", "PKG-PREMIUM"),
			),
			("simple", "Just keeping it neat", "Simple is good.", "", ("Suggest package", "PKG-ESSENTIAL")),
		],
	),
	(
		"today",
		"Now, how does it get done at the moment?",
		"Who looks after the yard today?",
		"Most people tell us the biggest cost of doing it yourself is time, and of a casual gardener is never knowing if they will arrive.",
		[
			(
				"self",
				"I do it myself",
				"Then you know the work. We give you your weekends back.",
				"",
				NOTHING,
			),
			(
				"gardener",
				"A gardener, when they come",
				"We're steady: the same crew on the same day.",
				"",
				NOTHING,
			),
			(
				"nobody",
				"Nobody, honestly",
				"No judgement. Many of our customers started right here.",
				"",
				NOTHING,
			),
		],
	),
	(
		"lastcut",
		"A little about the lawn itself.",
		"When did it last get a proper cut?",
		"Grass should never lose more than a third of its height in one cut. A long gap needs a clean-up before the weekly rhythm starts.",
		[
			("recent", "In the last two weeks", "Good, so it's easy to keep up.", "", NOTHING),
			(
				"month",
				"About a month ago",
				"Noted. We'll get it back in shape first.",
				"It's been a month since the last cut, so we start with a once-off clean-up.",
				("Add add-on", "SRV-CLEANUP"),
			),
			(
				"long",
				"Longer than that",
				"Noted. We'll get it back in shape first.",
				"It's been a while since the last cut, so we start with a once-off clean-up.",
				("Add add-on", "SRV-CLEANUP"),
			),
		],
	),
	(
		"bother",
		"When you look out of the window…",
		"What bothers you most?",
		"Weeds steal water and food from grass, and mowing alone spreads their seeds. What bothers you tells us what to fix first.",
		[
			(
				"bedweeds",
				"Weeds in the beds",
				"Thank you. Weeds are the first thing we deal with.",
				"Weeds in the beds bother you, so Standard turns and weeds them.",
				("Suggest package", "PKG-STANDARD"),
			),
			(
				"paveweeds",
				"Weeds through the paving",
				"Standard treats those on every visit.",
				"Weeds come through your paving, so Standard treats the hard surfaces.",
				("Suggest package", "PKG-STANDARD"),
			),
			(
				"patchy",
				"Patchy, tired grass",
				"That's very fixable.",
				"Your lawn looks tired, so Premium feeds it and controls the weeds.",
				("Suggest package", "PKG-PREMIUM"),
			),
			("time", "Finding the time", "Then leave it with us.", "", ("Suggest package", "PKG-ESSENTIAL")),
		],
	),
	(
		"home",
		"A quick one about your home.",
		"Is there a dog or a pool we should plan for?",
		"Dogs and pools change what a visit needs. We would rather plan for them than find out on the day.",
		[
			(
				"dog",
				"A dog (or two)",
				"Dogs are welcome. We'll scoop before we mow.",
				"You have a dog, so we added the weekly poop scoop.",
				("Add add-on", "SRV-POOP-SCOOP-ADDON"),
			),
			(
				"pool",
				"A pool",
				"We'll skim it on the same visit.",
				"You have a pool, so we added the weekly pool skim.",
				("Add add-on", "SRV-POOL-SKIM-ADDON"),
			),
			(
				"both",
				"Both",
				"A full house. We'll do both on the same visit.",
				"You have a dog and a pool, so we added the scoop and skim together.",
				("Add add-on", "SRV-BUNDLE-POOP-POOL-ADDON"),
			),
			("none", "Neither", "Quiet and easy.", "", NOTHING),
		],
	),
	(
		"look",
		"Nearly there.",
		"How do you like your lawn between visits?",
		"Weekly keeps grass short and strong. Every two weeks costs less a month and suits a lawn that grows slowly.",
		[
			(
				"sharp",
				"Always sharp",
				"Then we come every week.",
				"You like it always sharp, so we come every week.",
				("Set frequency", "Weekly"),
			),
			(
				"relaxed",
				"A little growth is fine",
				"Then every second week suits you, and costs less.",
				"A little growth is fine, so we come every second week.",
				("Set frequency", "Fortnightly"),
			),
		],
	),
	(
		"access",
		"One practical thing.",
		"How will our team get in?",
		"Our crew cannot cut what they cannot reach. A locked gate is easy to plan for, a surprise is not.",
		[
			("open", "The gate is open", "Perfect.", "", NOTHING),
			(
				"code",
				"It's locked, I'll share the code",
				"Thank you. We'll ask for it after you sign up.",
				"",
				NOTHING,
			),
			("home", "Someone will let you in", "Then we'll agree a time with you.", "", NOTHING),
		],
	),
	(
		"wow",
		"Last one, just for you.",
		"What would make you smile when you get home?",
		"We would rather aim at the thing you notice than the thing we like to do.",
		[
			(
				"edges",
				"Razor-sharp edges",
				"Every visit ends with the edges. Our favourite part too.",
				"",
				NOTHING,
			),
			(
				"lawn",
				"A thick, green lawn",
				"That's the goal.",
				"A thick green lawn would make you smile, so Premium feeds it.",
				("Suggest package", "PKG-PREMIUM"),
			),
			(
				"beds",
				"Beds without a single weed",
				"We'll go bed by bed.",
				"Weed-free beds would make you smile, so Standard turns and weeds them.",
				("Suggest package", "PKG-STANDARD"),
			),
			(
				"done",
				"Simply finding it done",
				"That's the whole idea.",
				"",
				("Suggest package", "PKG-ESSENTIAL"),
			),
		],
	),
]


def get_rows() -> list[dict]:
	"""The conversation as Campaign Question rows, one for each answer."""
	return [
		{
			"question_key": key,
			"lead_in": lead_in,
			"question": question,
			"why": why,
			"answer_key": answer_key,
			"answer_label": label,
			"answer_reply": reply,
			"reason": reason,
			"effect": effect,
			"effect_value": value,
		}
		for key, lead_in, question, why, answers in CONVERSATION
		for answer_key, label, reply, reason, (effect, value) in answers
	]


def seed_questions(campaign_name: str, deals: list[dict]) -> None:
	"""Fills a campaign that has no questions or an untouched earlier seed. A campaign whose deal names an answer the
	conversation lacks is left alone, so a deal never points at nothing."""
	# a migrate on a new site made the Campaign fields in this same run, so read its fields again
	frappe.clear_cache(doctype="Campaign")
	name = frappe.db.get_value("Campaign", {"campaign_name": campaign_name}, "name")
	if not name:
		return
	campaign = frappe.get_doc("Campaign", name)
	keys = {row.question_key for row in campaign.custom_questions}
	if keys and keys not in SEEDED_KEY_SETS:
		return
	rows = get_rows()
	answers = {f"{row['question_key']}:{row['answer_key']}" for row in rows}
	if any(deal.requires_answer and deal.requires_answer not in answers for deal in campaign.custom_deals):
		return
	campaign.custom_questions = []
	for row in rows:
		campaign.append("custom_questions", row)
	for deal in deals if not campaign.custom_deals else []:
		campaign.append("custom_deals", deal)
	campaign.save(ignore_permissions=True)
