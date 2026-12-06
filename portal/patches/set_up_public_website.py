"""Website Settings for the public site (spec 058).

Each value is set only when it is empty, so a later edit in Desk stays and a second run changes nothing."""

import frappe

from portal.services import offers

NAVIGATION = [
	("Services", "/services"),
	("About", "/about"),
	("Projects", "/projects"),
	("Blog", "/blog"),
	("Contact", "/contact"),
]
SOCIAL_LINKS = [
	("Facebook", "https://www.facebook.com/evergrolandscapers/"),
	("Instagram", "https://www.instagram.com/evergrolandscapers/"),
	("TikTok", "https://www.tiktok.com/@evergrolandscapers"),
	("WhatsApp", "https://wa.me/message/BZIZKN5BQ5G5P1"),
]
COPYRIGHT = "© Evergro Landscapers. Part of the Evergro Group."
ADDRESS = "66 HF Verwoerd St, Heidelberg, Gauteng"
# Staff, customers and the API have nothing to index. /login and the offer pages are not blocked here: they carry a
# noindex header, which a crawler can only read when it may fetch the page
ROBOTS = """User-agent: *
Disallow: /app
Disallow: /api/
Disallow: /portal
Disallow: /quote/
Disallow: /refer/
Disallow: /pay
"""


def execute():
	settings = frappe.get_doc("Website Settings")
	set_when_empty(settings, "call_to_action", "Get a free estimate")
	set_when_empty(settings, "call_to_action_url", f"/offer/{offers.STANDARD_SLUG}")
	set_when_empty(settings, "copyright", COPYRIGHT)
	set_when_empty(settings, "address", ADDRESS)
	set_when_empty(settings, "robots_txt", ROBOTS)
	set_when_empty(settings, "top_bar_items", [{"label": label, "url": url} for label, url in NAVIGATION])
	set_when_empty(
		settings,
		"footer_items",
		[{"label": label, "url": url} for label, url in [*NAVIGATION, *SOCIAL_LINKS]],
	)
	settings.save(ignore_permissions=True)


def set_when_empty(settings, fieldname: str, value) -> None:
	if not settings.get(fieldname):
		settings.set(fieldname, value)
