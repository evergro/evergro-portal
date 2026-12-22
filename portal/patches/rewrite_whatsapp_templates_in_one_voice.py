"""Move the 18 WhatsApp templates the portal made to the voice of spec 066 (none was submitted to Meta yet).

A template is rewritten only when its text still equals the text shipped before. One staff edited is left alone.
`service_paused` is now `plan_paused`, and `service_cancelled` goes with the customer's Cancel. Safe to run twice."""

import frappe

TEMPLATE = "WhatsApp Templates"
NOTIFICATION = "WhatsApp Notification"
# (template name, intro, label, closing) as shipped before spec 066
OLD = {
	"welcome": ("welcome to Evergro.", "Your account:", "We are glad to have you."),
	"quote_sent": ("your quote is ready.", "See it here:", "Thank you."),
	"visit_tomorrow": ("a reminder from Evergro.", "More here:", "See you then."),
	"visit_done": ("your visit is done.", "Details:", "Thank you."),
	"visit_moved": ("your visit has moved.", "Your schedule:", "Thank you."),
	"visit_skipped": ("your visit is skipped.", "Your schedule:", "Thank you."),
	"payment_link": ("your invoice is ready.", "Pay here:", "Thank you."),
	"payment_received": ("we received your payment.", "Receipt:", "Thank you."),
	"payment_failed": ("your payment did not go through.", "Fix it here:", "Thank you."),
	"card_expiring": ("your card is about to expire.", "Update it here:", "Thank you."),
	"plan_changed": ("your plan has changed.", "Your plan:", "Thank you."),
	"service_paused": ("your pause is confirmed.", "Your plan:", "Thank you."),
	"service_cancelled": ("your plan is cancelled.", "Your plan:", "Thank you."),
	"plan_resume_reminder": ("your pause ends soon.", "Your plan:", "Thank you."),
	"waitlist_joined": ("you are on our waiting list.", "Share it:", "Thank you."),
	"area_opened": ("we now visit your area.", "Your price:", "Thank you."),
	"security_new_device": ("a new device logged in.", "Secure it:", "Evergro"),
	"security_password_changed": ("your password changed.", "Secure it:", "Evergro"),
}
RENAMED = {"service_paused": "plan_paused"}
REMOVED = ("service_cancelled",)


# (category, intro, label, closing) of spec 066, kept here so this patch does not move when the words change again
VOICE = {
	"welcome": (
		"UTILITY",
		"welcome to Evergro Landscapers.",
		"Your portal:",
		"We are glad to have you with us.",
	),
	"quote_sent": ("UTILITY", "here is your Evergro quote.", "View it here:", "You do not need to log in."),
	"visit_tomorrow": (
		"UTILITY",
		"a reminder from Evergro Landscapers.",
		"Need to skip it?",
		"See you then.",
	),
	"visit_done": ("UTILITY", "today's visit is done.", "Photos and notes:", "Thank you."),
	"visit_moved": ("UTILITY", "there is a change to your visit.", "Your schedule:", "Thank you."),
	"visit_skipped": ("UTILITY", "we have skipped a visit for you.", "Your schedule:", "Thank you."),
	"payment_link": ("UTILITY", "your Evergro invoice is ready.", "View or pay it here:", "Thank you."),
	"payment_received": ("UTILITY", "thank you for your payment.", "Your payments:", "Thank you."),
	"payment_failed": (
		"UTILITY",
		"your card payment did not go through.",
		"Pay here:",
		"If you have already paid, thank you.",
	),
	"card_expiring": ("UTILITY", "your card is about to expire.", "Update it here:", "Thank you."),
	"plan_changed": ("UTILITY", "your plan has changed.", "Your plan:", "Thank you."),
	"plan_paused": ("UTILITY", "your plan is paused.", "Your plan:", "Thank you."),
	"plan_resume_reminder": ("UTILITY", "your pause ends soon.", "Confirm the date here:", "Thank you."),
	"waitlist_joined": (
		"UTILITY",
		"you are on the Evergro waitlist.",
		"Your link to share:",
		"We will message you when we start in your area.",
	),
	"area_opened": (
		"MARKETING",
		"good news from Evergro Landscapers.",
		"See your price:",
		"Reply STOP to stop offers.",
	),
	"security_new_device": (
		"UTILITY",
		"someone just logged in to your Evergro portal from a new device.",
		"If it was not you, reset your password here:",
		"and call us.",
	),
	"security_password_changed": (
		"UTILITY",
		"the password for your Evergro portal was just changed.",
		"If it was not you, reset it here:",
		"and call us.",
	),
}


def get_body(intro: str, label: str, closing: str) -> str:
	return f"Hi {{{{1}}}}, {intro} {{{{2}}}} {label} {{{{3}}}} {closing}"


def get_old_body(name: str) -> str:
	return get_body(*OLD[name])


def get_voice_body(name: str) -> str:
	return get_body(*VOICE[name][1:])


def is_unedited(name: str) -> bool:
	record = f"{name}-en"
	return bool(frappe.db.exists(TEMPLATE, record)) and (
		frappe.db.get_value(TEMPLATE, record, "template") == get_old_body(name)
	)


def make_template(name: str) -> str:
	record = f"{name}-en"
	if not frappe.db.exists(TEMPLATE, record):
		# db_insert: nothing is sent to Meta
		frappe.get_doc(
			{
				"doctype": TEMPLATE,
				"name": record,
				"template_name": name,
				"actual_name": name,
				"template": get_voice_body(name),
				"language": "en",
				"language_code": "en",
				"category": VOICE[name][0],
				"sample_values": "Thandi, Your visit is on Monday 4 May., https://example.com/portal",
			}
		).db_insert()
	return record


def rewrite(name: str) -> None:
	target = RENAMED.get(name, name)
	record = f"{name}-en"
	if target == name:
		values = {"template": get_voice_body(name), "category": VOICE[name][0]}
		frappe.db.set_value(TEMPLATE, record, values)
		return
	new_record = make_template(target)
	frappe.db.set_value(NOTIFICATION, {"template": record}, "template", new_record)
	frappe.db.delete(TEMPLATE, {"name": record})


def remove(name: str) -> None:
	record = f"{name}-en"
	frappe.db.delete(NOTIFICATION, {"template": record})
	frappe.db.delete(TEMPLATE, {"name": record})


def execute():
	if not frappe.db.exists("DocType", NOTIFICATION):
		return
	for name in OLD:
		if not is_unedited(name):
			continue
		if name in REMOVED:
			remove(name)
		else:
			rewrite(name)
