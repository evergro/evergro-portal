"""What the shell around every email of the site needs (spec 068): the sender card, the footer's contact details and
the once-only rules. `templates/emails/standard.html` draws it."""

import re
from urllib.parse import urlparse

import frappe
from bs4 import BeautifulSoup
from frappe import _
from frappe.utils import now_datetime, strip_html

from portal.services import email_design
from portal.services.message_blocks import get_support_phone
from portal.website.context import get_company, get_contact

SETTINGS = "Evergro Portal Settings"
CARD_CLASS = "evergro-sender-card"
DEFAULT_TITLE = "Client Services"
# Left after `email_design` only when a design is not built of table rows: it then keeps its own
OWN_HEADER = ("Logo%20Landscape%20White.png", "Logo Landscape White.png", ">evergro</p>")
# A person's card, also one the Desk's editor stripped of its class
PERSON_CARD = re.compile(r"\|\s*Evergro Landscapers\s*<")
OWN_FOOTER = ("@evergrolandscapers",)
MARKUP = re.compile(r"(<style\b.*?</style>|<[^>]*>)", re.DOTALL)
DAY = (
	r"(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day \d{1,2} "
	r"(?:January|February|March|April|May|June|July|August|September|October|November|December)(?: \d{4})?"
)
# SAL-QTN-2026-00042, but not the same letters inside a link written out
DOCUMENT_NUMBER = r"(?<![\w/=-])[A-Z]{2,}(?:-[A-Z]+)*-\d{4}-\d+"
PREHEADER = re.compile(r'<div class="evergro-preheader"[^>]*>.*?</div>', re.DOTALL)
SOCIALS = (
	("Facebook", "https://facebook.com/evergrolandscapers", "facebook"),
	("Instagram", "https://instagram.com/evergrolandscapers", "instagram"),
	("TikTok", "https://tiktok.com/@evergrolandscapers", "tiktok"),
)


def get_email_shell(content: str | None) -> dict:
	"""What the shell adds to `content`, and what it leaves out because the content has it already."""
	content = content or ""
	preheader = PREHEADER.search(content)
	if preheader:
		content = content.replace(preheader.group(0), "", 1)
	design = email_design.take_out(keep_whole(content))
	content = design["content"]
	own = get_unquoted(content)
	has_footer = any(marker in own for marker in OWN_FOOTER)
	has_card = has_footer or CARD_CLASS in own or bool(PERSON_CARD.search(own))
	return {
		"content": content,
		"preheader": preheader.group(0) if preheader else "",
		"has_header": any(marker in own for marker in OWN_HEADER),
		"has_footer": has_footer,
		"is_full_width": design["is_full_width"],
		"card": None if has_card else get_team_card(),
		"footer": None if has_footer else get_footer_details(year=now_datetime().year),
	}


def keep_whole(content: str) -> str:
	"""A day, a document number or the office's phone number does not break in two on a phone, however the message
	came to say it. The Desk's editor drops styles and no-break spaces, so this is done when the email is built."""
	phone = get_support_phone()
	whole = "|".join(filter(None, (DAY, DOCUMENT_NUMBER, re.escape(phone))))
	parts = MARKUP.split(content)
	# The odd parts are the markup itself, which is left as it is
	parts[::2] = [
		re.sub(whole, r'<span style="white-space:nowrap">\g<0></span>', text) for text in parts[::2]
	]
	return "".join(parts)


def get_unquoted(content: str) -> str:
	"""The new part of a reply: an old header or footer in the quoted history does not count."""
	if "<blockquote" not in content:
		return content
	soup = BeautifulSoup(content, "html.parser")
	for quote in soup.find_all("blockquote"):
		quote.extract()
	return str(soup)


def get_sender_card(quotation=None) -> str:
	"""A Jinja method: the card of the person who made `quotation`, else the team's. The shell then adds no second one.

	`{{ get_sender_card(doc) }}` in a quote follow-up."""
	from portal.services.quote_follow_up import get_quote_sender_user

	user = get_quote_sender_user(quotation) if quotation else None
	card = get_person_card(frappe.db.get_value("User", user, "full_name")) if user else get_team_card()
	return render_card(card)


def render_card(card: dict) -> str:
	return frappe.render_template("templates/emails/evergro_sender_card.html", {"card": card})


def render_footer(details: dict) -> str:
	return frappe.render_template("templates/emails/evergro_footer.html", {"footer": details})


def get_team_card() -> dict:
	return get_card("EL", _("The Evergro Landscapers team"), _("Your Friendly Neighbourhood Landscapers"))


def get_person_card(full_name: str) -> dict:
	words = full_name.split()
	initials = "".join(word[0] for word in (words[:1] + words[1:][-1:])).upper()
	title = frappe.db.get_single_value(SETTINGS, "staff_signature_title") or DEFAULT_TITLE
	return get_card(initials, full_name, f"{title} | Evergro Landscapers")


def get_card(initials: str, name: str, title: str) -> dict:
	company = get_company()
	# The company's public website only: never the address of this ERP site
	website = frappe.get_cached_value("Company", company, "website") if company else None
	if website and "//" not in website:
		website = f"https://{website}"
	return {
		"initials": initials,
		"name": name,
		"title": title,
		"website": website,
		"website_label": urlparse(website).netloc if website else None,
	}


def get_footer_details(year: int | None = None, base: str = "") -> dict:
	contact = get_contact(get_company())
	return {
		"address": get_address_line(contact["address"]),
		"phone": get_support_phone(),
		"email": contact["email"],
		"year": year,
		# With no base, the site's address of the day is put in front when an email is built
		"socials": [
			{"name": name, "url": url, "icon": f"{base}/assets/portal/images/social/{icon}.png"}
			for name, url, icon in SOCIALS
		],
	}


def get_address_line(address: dict | None) -> str:
	"""The Company's address, else the one of the website's footer."""
	if address:
		parts = (address.get(key) for key in ("address_line1", "city", "state", "pincode"))
		return ", ".join(part for part in parts if part)
	website_address = frappe.db.get_single_value("Website Settings", "address") or ""
	return " ".join(strip_html(website_address.replace("<br>", " ")).split())
