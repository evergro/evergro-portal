"""Every WhatsApp word the portal ships, from the copy deck of spec 068 (Part B), so it is replaced in one place.

The templates are submitted to Meta as they are, so they are stored untranslated. The replies go out inside the 24
hours a customer's tap opens, and the code translates them when it sends them. A reply pair is ("I", "we"): "I" when
the person who made the quote is known. Sample values hold no comma, because `frappe_whatsapp` splits them on it."""

from typing import NamedTuple

from portal.services.quote_decline import REASONS

FOOTER = "From your friendly neighbourhood landscapers"
STOP_FOOTER = "Reply STOP to stop these messages"
CHANGE_LABEL = "Change something"
NOT_NOW_LABEL = "Not now"
# Buttons of our own reply messages, known again by these ids
CHANGE_MY_QUOTE = ("change_quote", "Change my quote")
NO_THANKS = ("no_thanks", "No, thank you")
FOLLOW_UP_DAYS = (1, 3, 7)
FOLLOW_UP_KIND = "Quote Follow-up Day {0}"
REVIEW_TEMPLATE = "visit_done_review"


class Button(NamedTuple):
	label: str
	# "link" is this message's own link, a path is a fixed page, "review" is the Google review address, None a quick reply
	url: str | None = "link"


class Message(NamedTuple):
	kind: str
	name: str
	body: str
	buttons: tuple
	header: str | None = None
	category: str = "UTILITY"
	footer: str = FOOTER
	samples: tuple = ("Thandi",)
	# The WhatsApp Notification, named after the kind unless two templates share a kind
	notification: str | None = None
	# The PDF of the quote rides along as the header
	has_document: bool = False


def get_body(*paragraphs: str) -> str:
	return "\n\n".join(("Hi {{1}},", *paragraphs))


def make(kind, name, header, paragraphs, button, sample, **options) -> Message:
	return Message(
		kind, name, get_body(*paragraphs), (Button(button),), header, samples=("Thandi", sample), **options
	)


SECURITY_BUTTON = Button("Reset my password", "/login?forgot=1")
SECURITY_ADVICE = (
	"If it was you, there is nothing to do.",
	"If it was not, reset your password now and then call us.",
)

MESSAGES = (
	make(
		"Welcome",
		"welcome",
		"Welcome to Evergro Landscapers",
		(
			"Thank you for choosing us. We are glad to have you.",
			"{{2}}",
			"You can see your visits and invoices in your portal. No password needed: we email you a link to log in.",
		),
		"Log in to my portal",
		"Your first visit is on Monday 4 January. Your plan is billed on the 15th.",
	),
	make(
		"Quote Sent",
		"quote_sent",
		None,
		(
			"Here is your quote from Evergro Landscapers.",
			"{{2}}",
			"You can look through it and accept it on your phone. You do not need to log in.",
		),
		"View my quote",
		"Quote SAL-QTN-2026-00065 is ready. Accept it to start your plan.",
		has_document=True,
	),
	make(
		"Visit Tomorrow",
		"visit_tomorrow",
		"Your visit is tomorrow",
		("{{2}}", "Need to skip this one? You can do it from the button below.", "See you then."),
		"See or skip my visit",
		"Your visit is tomorrow between 07:00 and 12:00. Please make sure the crew can get in.",
	),
	make(
		"Visit Done",
		"visit_done",
		"Your visit is done",
		("{{2}}", "If something is not right, reply here and tell us. Thank you."),
		"See my visit",
		"Sipho and Zanele finished at 09:10. See the before and after photos.",
	),
	Message(
		"Visit Done",
		REVIEW_TEMPLATE,
		get_body(
			"{{2}}",
			"Happy with the work? A short Google review helps other people near you find us. Thank you.",
		),
		(Button("See my visit"), Button("Rate us on Google", "review")),
		"Your visit is done",
		category="MARKETING",
		footer=STOP_FOOTER,
		samples=("Thandi", "Sipho and Zanele finished at 09:10."),
		notification="Visit Done Review",
	),
	make(
		"Visit Moved",
		"visit_moved",
		"About your visit",
		("{{2}}", "If the date does not suit you, reply here and we will help. Thank you."),
		"See my visit",
		"We have moved your visit as you asked. Your new date is Wednesday 23 December.",
	),
	make(
		"Visit Skipped",
		"visit_skipped",
		"About your visits",
		("{{2}}", "You can see what is coming up in your portal. Thank you."),
		"Open my portal",
		"We have skipped your Wednesday 23 December visit as you asked. Your price does not change.",
	),
	make(
		"Invoice Issued",
		"payment_link",
		"Your invoice is ready",
		("{{2}}", "If you have already paid, thank you, and please ignore this."),
		"View or pay invoice",
		"Invoice IN-0042 for R850 is ready. Please pay by Friday 1 January.",
	),
	make(
		"Payment Received",
		"payment_received",
		"We have your payment",
		("{{2}}", "There is nothing more you need to do."),
		"See my payments",
		"Thank you. We have your payment of R850 for invoice IN-0042.",
	),
	make(
		"Payment Failed",
		"payment_failed",
		"Your card payment did not go through",
		(
			"{{2}}",
			"If you have already paid, thank you, and please ignore this. If you need help, reply here.",
		),
		"Pay now",
		"Your card was declined for invoice IN-0042 (R850). Please pay now or add another card.",
	),
	make(
		"Card Expiring",
		"card_expiring",
		"Your card is about to expire",
		("{{2}}", "It takes about a minute. Thank you."),
		"Update my card",
		"Your Visa ending 4242 expires at the end of January. Add a new card to avoid a failed payment.",
	),
	make(
		"Plan Changed",
		"plan_changed",
		"Your plan has changed",
		(
			"{{2}}",
			"There is nothing you need to do. If you did not expect this, reply here and we will help.",
		),
		"See my plan",
		"Your plan at 14 Protea Road is now R850 a month from your next invoice.",
	),
	make(
		"Price Change",
		"price_change",
		"Your new price",
		(
			"{{2}}",
			"Your visits stay as they are, and there is nothing you need to do. If you have a question about it, reply here.",
		),
		"See my plan",
		"Your plan at 14 Protea Road goes from R850 to R918 a month from your invoice of 12 February 2027.",
	),
	make(
		"Plan Paused",
		"plan_paused",
		"Your pause is booked",
		(
			"{{2}}",
			"There is nothing you need to do. If you did not ask for this, reply here and we will help.",
		),
		"See my plan",
		"Your plan at 14 Protea Road is paused from 1 January until 1 March.",
	),
	make(
		"Plan Resume Reminder",
		"plan_resume_reminder",
		"Your plan restarts soon",
		("{{2}}", "If we do not hear from you, your plan restarts on that date."),
		"Confirm the date",
		"Your plan at 14 Protea Road restarts on Monday 1 March.",
	),
	make(
		"Waitlist Joined",
		"waitlist_joined",
		"You are on our waitlist",
		(
			"{{2}}",
			"Do you know a neighbour who would like us to come too? Send them this message or the link in the button.",
			"We will message you when we start in your area.",
		),
		"Open the link",
		"We do not cut lawns in Auckland Park yet. So far 2 of 8 neighbours have joined.",
		category="MARKETING",
		footer=STOP_FOOTER,
	),
	make(
		"Area Opened",
		"area_opened",
		"Good news from Evergro Landscapers",
		(
			"You asked us to tell you when we start in your area.",
			"{{2}}",
			"Your details are already filled in, so it only takes a minute.",
		),
		"Get my price",
		"We now cut lawns in Auckland Park and your price is ready.",
		category="MARKETING",
		footer=STOP_FOOTER,
	),
	Message(
		"New Login",
		"security_new_device",
		get_body(
			"Someone just logged in to your Evergro portal from a new device.", "{{2}}", *SECURITY_ADVICE
		),
		(SECURITY_BUTTON,),
		"New login to your portal",
		samples=("Thandi", "It was on iPhone Safari on Tuesday 22 December at 09:12."),
	),
	Message(
		"Password Changed",
		"security_password_changed",
		get_body("The password for your Evergro portal was just changed.", "{{2}}", *SECURITY_ADVICE),
		(SECURITY_BUTTON,),
		"Your password was changed",
		samples=("Thandi", "This was on Tuesday 22 December at 09:12."),
	),
	make(
		"Sign-up Reminder",
		"sign_up_reminder",
		"Your sign-up is not finished",
		("{{2}}", "If you have already paid, thank you."),
		"Finish my sign-up",
		"No visit to your yard is booked yet. Please pay by Friday 25 December 2026.",
	),
)

FOLLOW_UP_BUTTONS = (Button(CHANGE_LABEL, None), Button(NOT_NOW_LABEL, None), Button("View my quote"))
# Day: (body from a person, its samples, body from the team, its samples)
FOLLOW_UP_BODIES = {
	1: (
		"Hi {{1}}, it's {{2}} from Evergro Landscapers.\n\n"
		"I just want to make sure the quote I sent on {{3}} for your {{4}} reached you.\n\n"
		"Is there anything I can explain or change?",
		("Thandi", "Ntando", "Tuesday 15 December", "yard"),
		"Hi {{1}}, it's the Evergro Landscapers team.\n\n"
		"We just want to make sure the quote we sent on {{2}} for your {{3}} reached you.\n\n"
		"Is there anything we can explain or change?",
		("Thandi", "Tuesday 15 December", "yard"),
	),
	3: (
		"Hi {{1}}, it's {{2}} from Evergro again.\n\n"
		"Is your quote for *{{3}}* right for you? If you would like another plan, size or day, tell me and I will look at it.\n\n"
		"If you are happy with it, you can accept it on your phone.",
		("Thandi", "Ntando", "R850"),
		"Hi {{1}}, it's the Evergro team again.\n\n"
		"Is your quote for *{{2}}* right for you? If you would like another plan, size or day, tell us and we will look at it.\n\n"
		"If you are happy with it, you can accept it on your phone.",
		("Thandi", "R850"),
	),
	7: (
		"Hi {{1}}, it's {{2}} from Evergro. This is my last message about your quote.\n\n"
		"Quote {{3}} for your {{4}} stays open until {{5}}. If the time is not right, that is completely fine.\n\n"
		"Thank you for giving us the chance.",
		("Thandi", "Ntando", "SAL-QTN-2026-00065", "yard", "Thursday 14 January 2027"),
		"Hi {{1}}, it's the Evergro team. This is our last message about your quote.\n\n"
		"Quote {{2}} for your {{3}} stays open until {{4}}. If the time is not right, that is completely fine.\n\n"
		"Thank you for giving us the chance.",
		("Thandi", "SAL-QTN-2026-00065", "yard", "Thursday 14 January 2027"),
	),
}
# Day 7 of a quote with no valid till date
NO_VALID_TILL = "you decide"


def get_follow_up_template(day: int, is_person: bool) -> str:
	return f"quote_follow_up_day_{day}" + ("" if is_person else "_team")


def get_follow_ups() -> tuple:
	messages = []
	for day, (body, samples, team_body, team_samples) in FOLLOW_UP_BODIES.items():
		kind = FOLLOW_UP_KIND.format(day)
		for is_person, text, sample in ((True, body, samples), (False, team_body, team_samples)):
			messages.append(
				Message(
					kind,
					get_follow_up_template(day, is_person),
					text,
					FOLLOW_UP_BUTTONS,
					category="MARKETING",
					footer=STOP_FOOTER,
					samples=sample,
					notification=kind if is_person else f"{kind} Team",
				)
			)
	return tuple(messages)


def get_messages() -> tuple:
	return MESSAGES + get_follow_ups()


# "Change something": the form, or the question when no published form exists

FORM_INTRO = (
	"Of course, {first}. Tell me what you would like to change on quote {quote} and I will look at it.",
	"Of course, {first}. Tell us what you would like to change on quote {quote} and we will look at it.",
)
FORM_FOOTER = "It takes less than a minute"
FORM_BUTTON = "Open the form"
QUESTION = (
	"Of course, {first}. What would you like to change on quote {quote}? For example the plan, how often we come, the size, the day or the extras. Type it here in one message and I will look at it.",
	"Of course, {first}. What would you like to change on quote {quote}? For example the plan, how often we come, the size, the day or the extras. Type it here in one message and we will look at it.",
)
THANKS_TYPED = (
	"Thank you, {first}. I have your message about quote {quote}. I will look at it and come back to you here.",
	"Thank you, {first}. We have your message about quote {quote}. We will look at it and come back to you here.",
)
THANKS_FORM = (
	"Thank you, {first}. I have your request to change {changes} on quote {quote}. I will look at it and come back to you {contact}.",
	"Thank you, {first}. We have your request to change {changes} on quote {quote}. We will look at it and come back to you {contact}.",
)
THANKS_FORM_OTHER = (
	"Thank you, {first}. I have your request about quote {quote}. I will look at it and come back to you {contact}.",
	"Thank you, {first}. We have your request about quote {quote}. We will look at it and come back to you {contact}.",
)
QUOTE_CLOSED = (
	"Hi {first}, quote {quote} is already accepted or closed. If you need something, just type it here and I will help.",
	"Hi {first}, quote {quote} is already accepted or closed. If you need something, just type it here and we will help.",
)
QUOTE_EXPIRED = (
	"Quote {quote} has run out, {first}, but that is easy to fix. Tell me here what you need and I will make you a new one.",
	"Quote {quote} has run out, {first}, but that is easy to fix. Tell us here what you need and we will make you a new one.",
)

# "Not now": the list of reasons and the reply to each

REASON_QUESTION = (
	"No problem, {first}, and thank you for telling me. What is the main reason? It helps me quote better next time.",
	"No problem, {first}, and thank you for telling us. What is the main reason? It helps us quote better next time.",
)
REASON_BUTTON = "Choose a reason"
REASON_SECTION = "Main reason"
# The titles are the stored lost reasons of `quote_decline.REASONS`, in the same order
REASON_DESCRIPTIONS = dict(
	zip(
		REASONS,
		(
			"It costs more than I want to spend",
			"I have chosen another company",
			"Maybe later",
			"The work on the quote is not what I need",
			"None of these",
		),
		strict=True,
	)
)
TOO_EXPENSIVE, FOUND_ANOTHER, NOT_NEEDED, WRONG_SCOPE, OTHER_REASON = REASONS
REASON_REPLIES = {
	TOO_EXPENSIVE: (
		"Thank you for being honest, {first}. I have closed quote {quote} for now. {smaller} Would you like me to look at it?",
		"Thank you for being honest, {first}. We have closed quote {quote} for now. {smaller} Would you like us to look at it?",
	),
	FOUND_ANOTHER: (
		"Thank you for telling me, {first}. I have closed quote {quote}. I hope it goes well, and you are welcome to message me if you ever need us.",
		"Thank you for telling us, {first}. We have closed quote {quote}. We hope it goes well, and you are welcome to message us if you ever need us.",
	),
	NOT_NEEDED: (
		"That is fine, {first}. I have closed quote {quote}. When you are ready, send me a message here and I will help you.",
		"That is fine, {first}. We have closed quote {quote}. When you are ready, send us a message here and we will help you.",
	),
	WRONG_SCOPE: (
		"Sorry I did not get it right, {first}. I have closed quote {quote} for now. Would you like to tell me what you need, so that I can change it?",
		"Sorry we did not get it right, {first}. We have closed quote {quote} for now. Would you like to tell us what you need, so that we can change it?",
	),
	OTHER_REASON: (
		"Thank you, {first}. I have closed quote {quote}. If you would like to tell me more, just type it here. I will read it.",
		"Thank you, {first}. We have closed quote {quote}. If you would like to tell us more, just type it here. We will read it.",
	),
}
SMALLER_PLAN = "A smaller plan, or a visit every two weeks, may suit you better."
SMALLER_ONCE = "Leaving something out, or doing it in parts, may suit you better."
# Reasons that offer to change the quote; the others say how to open it again
REASONS_TO_CHANGE = (TOO_EXPENSIVE, WRONG_SCOPE)
OPEN_AGAIN = "If you change your mind, you can open it again from your quote link until {valid_until}."
NO_THANKS_REPLY = (
	"Thank you for your time, {first}. You are welcome to message me any time.",
	"Thank you for your time, {first}. You are welcome to message us any time.",
)

# The form (a WhatsApp Flow), one screen for everybody

FLOW_NAME = "quote_change_request"
FLOW_SCREEN = "CHANGE_QUOTE"
FLOW_TITLE = "Change my quote"
FLOW_HEADING = "What would you like to change?"
CHANGES_LABEL = "Tick all that apply"
NOTE_LABEL = "In your own words"
NOTE_HELP = "For example: every two weeks instead of weekly."
CONTACT_LABEL = "Best way to reach you"
SEND_LABEL = "Send my request"
# id: (title, description)
CHANGES = {
	"plan": ("The plan", "Essential, Standard or Premium"),
	"frequency": ("How often we come", "Weekly or every two weeks"),
	"size": ("The size", "The area we quoted for"),
	"day": ("The day", "The day of the week that suits you"),
	"extras": ("The extras", "Add something or take it out"),
	"other": ("Something else", "Tell us in your own words below"),
}
# id: (title, how the reply says it)
CONTACTS = {
	"whatsapp": ("WhatsApp", "here on WhatsApp"),
	"phone": ("Phone call", "by phone"),
	"email": ("Email", "by email"),
}

# What staff read (deck B6). No ToDo starts with "Phone ", which marks the follow-up calls

TODO_CHANGE_START = (
	"{customer} answered your WhatsApp and wants to change quote {quote}.",
	"{customer} answered our WhatsApp and wants to change quote {quote}.",
)
TODO_TO_CHANGE = "To change: {changes}."
TODO_IN_WORDS = 'In their words: "{note}".'
TODO_REACH = "Reach them: {contact}."
TODO_SEE_MESSAGE = "see their message"
TODO_ON_WHATSAPP = "on WhatsApp"
TODO_CHANGE_END = (
	"Change the quote, send it again and let them know. We told them you would come back to them.",
	"This quote has no maker, so please take it. Change the quote, send it again and let them know. We told them we would come back to them.",
)
DECLINE_COMMENT = "{customer} said not now to quote {quote} on WhatsApp. Reason: {reason}."
TODO_SAID_MORE = (
	'{customer} said more about why your quote {quote} is not for them: "{note}". Please read it and answer if it needs an answer.',
	'{customer} said more about why quote {quote} is not for them: "{note}". Please read it and answer if it needs an answer.',
)
TODO_WROTE = '{customer} wrote on WhatsApp about quote {quote}: "{note}". Please read it and answer.'
REOPEN_COMMENT = "Reopened by the customer on WhatsApp."
