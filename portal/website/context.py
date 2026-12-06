"""What every public page knows: the Company's contact details, the standard offer link, the canonical address and the
business's structured data (spec 058). Frappe calls `update_context` for each page it builds, so nothing here reads the
visitor's session: a page's HTML is cached for everyone."""

import os

import frappe
from frappe.contacts.doctype.address.address import get_default_address

from portal.services import offers
from portal.website import blog, images, seo

# The shell's own styles. Other apps' bundles (ERPNext's web bundle) are not used by it and block the first paint
OWN_STYLESHEET_PREFIX = "/assets/portal/"


def update_context(context) -> dict:
	company = get_company()
	contact = get_contact(company)
	social_links = [item.url for item in context.get("footer_items") or [] if item.url.startswith("http")]
	head = seo.get_head(context, contact, social_links)
	extra = {}
	if context.get("doctype") == "Blog Post":
		extra["latest_posts"] = blog.get_latest_posts(3, context.get("route"))
		extra["content"] = images.add_image_attributes(context.get("content"), context.get("title"))
	return {
		**extra,
		"web_include_css": get_versioned_stylesheets(context),
		"site_phone": contact["phone"],
		"site_email": contact["email"],
		"site_whatsapp_url": f"https://wa.me/{contact['whatsapp']}" if contact["whatsapp"] else None,
		"site_area": (contact["address"] or {}).get("state"),
		"site_address": frappe.db.get_single_value("Website Settings", "address", cache=True),
		"standard_offer_url": get_standard_offer_url(),
		"seo_title": seo.get_title(context),
		"head_include": (context.get("head_include") or "") + head,
	}


def get_versioned_stylesheets(context) -> list:
	"""Browsers and Cloudflare keep /assets files for a long time, so each of ours carries its last-changed time and a new
	deploy is seen at once."""
	stylesheets = []
	for href in context.get("web_include_css") or []:
		if not href.startswith(OWN_STYLESHEET_PREFIX):
			continue
		path = frappe.get_app_path("portal", "public", *href.removeprefix(OWN_STYLESHEET_PREFIX).split("/"))
		stylesheets.append(f"{href}?v={int(os.path.getmtime(path))}" if os.path.exists(path) else href)
	return stylesheets


def get_standard_offer_url() -> str:
	return f"/offer/{offers.STANDARD_SLUG}"


def get_company() -> str | None:
	return frappe.defaults.get_global_default("company")


def get_contact(company: str | None) -> dict:
	if not company:
		return {"phone": None, "email": None, "whatsapp": None, "address": None}
	phone, email, whatsapp = frappe.get_cached_value(
		"Company", company, ["phone_no", "email", "custom_whatsapp"]
	)
	return {"phone": phone, "email": email, "whatsapp": whatsapp, "address": get_address(company)}


def get_address(company: str) -> dict | None:
	name = get_default_address("Company", company)
	if not name:
		return None
	fields = ["address_line1", "city", "state", "pincode", "country"]
	return dict(zip(fields, frappe.get_cached_value("Address", name, fields), strict=True))
