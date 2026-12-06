"""Website Settings for the public site, and Terms and Privacy as Web Pages (spec 058).

Each value is set only when it is empty and each page only when missing, so a later edit in Desk stays and a second run
changes nothing."""

import os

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
# Customers use /portal and /login; staff use /app. Search engines have nothing to index in them
ROBOTS = """User-agent: *
Disallow: /app
Disallow: /api/
Disallow: /portal
Disallow: /login
Disallow: /quote/
Disallow: /refer/
Disallow: /pay
"""
WEB_PAGES = [
	{
		"route": "terms-and-conditions",
		"title": "Terms & Conditions",
		"meta_description": "The terms for estimates, bookings, maintenance plans and payments with Evergro Landscapers.",
	},
	{
		"route": "privacy",
		"title": "Privacy Policy",
		"meta_description": "How Evergro Landscapers collects, uses and protects your personal information under POPIA.",
	},
]


def execute():
	settings = frappe.get_doc("Website Settings")
	set_when_empty(settings, "call_to_action", "Get a free estimate")
	set_when_empty(settings, "call_to_action_url", f"/offer/{offers.STANDARD_SLUG}")
	set_when_empty(settings, "copyright", COPYRIGHT)
	set_when_empty(settings, "address", ADDRESS)
	set_when_empty(settings, "robots_txt", ROBOTS)
	set_when_empty(settings, "top_bar_items", [{"label": label, "url": url} for label, url in NAVIGATION])
	set_when_empty(
		settings, "footer_items", [{"label": label, "url": url} for label, url in [*NAVIGATION, *SOCIAL_LINKS]]
	)
	settings.save(ignore_permissions=True)
	for page in WEB_PAGES:
		make_web_page(page)


def set_when_empty(settings, fieldname: str, value) -> None:
	if not settings.get(fieldname):
		settings.set(fieldname, value)


def make_web_page(page: dict) -> None:
	if frappe.db.exists("Web Page", {"route": page["route"]}):
		return
	# get_app_path turns hyphens in a file name into underscores, so the path is built by hand
	with open(os.path.join(frappe.get_app_path("portal"), "website", "pages", f"{page['route']}.html")) as handle:
		body = handle.read()
	frappe.get_doc(
		{
			"doctype": "Web Page",
			"title": page["title"],
			"route": page["route"],
			"published": 1,
			"show_title": 0,
			"content_type": "HTML",
			"main_section_html": f'<div class="prose"><h1>{page["title"]}</h1>\n{body}</div>',
			"meta_title": f"{page['title']} | Evergro Landscapers",
			"meta_description": page["meta_description"],
			"full_width": 1,
		}
	).insert(ignore_permissions=True)
