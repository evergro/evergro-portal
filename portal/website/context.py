"""What every public page knows: the Company's contact details, the standard offer link, the canonical address and the
business's structured data (spec 058). Frappe calls `update_context` for each page it builds, so nothing here reads the
visitor's session: a page's HTML is cached for everyone."""

import json
import os

import frappe
from frappe.contacts.doctype.address.address import get_default_address
from frappe.utils import cint, get_url

from portal.services import offers
from portal.website import blog

BUSINESS_NAME = "Evergro Landscapers"


def update_context(context) -> dict:
	company = get_company()
	contact = get_contact(company)
	head = [get_canonical_tag(), get_structured_data(contact, context)]
	extra = {}
	if context.get("doctype") == "Blog Post":
		extra["latest_posts"] = blog.get_latest_posts(3, context.get("route"))
	return {
		**extra,
		"web_include_css": get_versioned_stylesheets(context),
		"site_phone": contact["phone"],
		"site_email": contact["email"],
		"site_address": frappe.db.get_single_value("Website Settings", "address", cache=True),
		"standard_offer_url": get_standard_offer_url(),
		"head_include": (context.get("head_include") or "") + "".join(head),
	}


def get_versioned_stylesheets(context) -> list:
	"""Browsers and Cloudflare keep /assets files for a long time, so each of ours carries its last-changed time and a new
	deploy is seen at once."""
	stylesheets = []
	for href in context.get("web_include_css") or []:
		path = frappe.get_app_path("portal", "public", *href.removeprefix("/assets/portal/").split("/"))
		if href.startswith("/assets/portal/") and os.path.exists(path):
			href = f"{href}?v={int(os.path.getmtime(path))}"
		stylesheets.append(href)
	return stylesheets


def get_standard_offer_url() -> str:
	return f"/offer/{offers.STANDARD_SLUG}"


def get_company() -> str | None:
	return frappe.defaults.get_global_default("company")


def get_contact(company: str | None) -> dict:
	if not company:
		return {"phone": None, "email": None, "address": None}
	phone, email = frappe.get_cached_value("Company", company, ["phone_no", "email"])
	return {"phone": phone, "email": email, "address": get_address(company)}


def get_address(company: str) -> dict | None:
	name = get_default_address("Company", company)
	if not name:
		return None
	fields = ["address_line1", "city", "state", "pincode", "country"]
	return dict(zip(fields, frappe.get_cached_value("Address", name, fields), strict=True))


def get_canonical_tag() -> str:
	request = getattr(frappe.local, "request", None)
	path = request.path if request else "/"
	page = cint(frappe.form_dict.get("page"))
	# A later page of the blog list is its own address; the first page is the list itself
	query = f"?page={page}" if page > 1 else ""
	return f'<link rel="canonical" href="{frappe.utils.escape_html(get_url(path) + query)}">'


def get_structured_data(contact: dict, context) -> str:
	data = {
		"@context": "https://schema.org",
		"@type": "LocalBusiness",
		"name": BUSINESS_NAME,
		"url": get_url("/"),
		"logo": get_url("/assets/portal/images/Logo%20Landscape%20Black.png"),
		"telephone": contact["phone"],
		"email": contact["email"],
		"address": get_postal_address(contact["address"]),
		"sameAs": [item.url for item in context.get("footer_items") or [] if item.url.startswith("http")],
	}
	data = {key: value for key, value in data.items() if value}
	# A "</" inside the JSON would end the script tag early
	payload = json.dumps(data).replace("</", "<\\/")
	return f'<script type="application/ld+json">{payload}</script>'


def get_postal_address(address: dict | None) -> dict | None:
	if not address:
		return None
	return {
		"@type": "PostalAddress",
		"streetAddress": address["address_line1"],
		"addressLocality": address["city"],
		"addressRegion": address["state"],
		"postalCode": address["pincode"],
		"addressCountry": address["country"],
	}
