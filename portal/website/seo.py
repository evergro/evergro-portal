"""What a search engine and a social network read from every public page (spec 058): title, description, canonical,
Open Graph and Twitter cards, structured data and the robots rules.

Every address is built with `get_url`, which starts from the site's `host_name`. The cutover from the ERP host to the
website host is therefore one setting, and no page names a host of its own."""

import json
import re

import frappe
from frappe.utils import escape_html, get_url

from portal.services import google_rating
from portal.website import titles
from portal.website.indexing import is_indexable

BUSINESS_NAME = titles.BUSINESS_NAME
DEFAULT_IMAGE = "/assets/portal/images/site/lawn-mowing.webp"
LOGO = "/assets/portal/images/Logo%20Landscape%20Black.png"
# Google asks for a price bracket on a LocalBusiness. Our prices depend on the size of each lawn, so a bracket, not a rand range
PRICE_RANGE = "$$"
FEED = "/rss.xml"


def add_robots_header(response, request=None, **_ignored):
	"""A header, not only a meta tag: it covers the single page app and the pages a crawler cannot read the head of."""
	# Frappe passes no response when the request already failed; touching it would hide the real error behind this one
	if response is None:
		return response
	path = getattr(frappe.local, "request", None) and frappe.local.request.path
	if (path and not is_indexable(path)) or response.status_code >= 400:
		response.headers["X-Robots-Tag"] = "noindex, nofollow"
	return response


def get_international_phone(phone: str | None) -> str | None:
	"""South African numbers are written 082 925 4447; search engines want +27829254447."""
	digits = re.sub(r"\D", "", phone or "")
	if digits.startswith("27"):
		return f"+{digits}"
	if digits.startswith("0") and len(digits) == 10:
		return f"+27{digits[1:]}"
	return f"+{digits}" if digits else None


def get_description(context) -> str:
	"""A Blog Post keeps what an editor wrote; Frappe fills `meta_description` with the first 140 characters of the
	intro on every save, and that cut is not an edit, so the whole intro is used instead."""
	text = context.get("description") or context.get("blog_intro") or ""
	if context.get("doctype") == "Blog Post":
		intro = context.get("blog_intro") or ""
		edited = context.get("meta_description") and context.get("meta_description") != intro[:140]
		text = context.get("meta_description") if edited else intro or text
	return titles.build_description(text)


def get_title(context) -> str:
	"""Frappe puts the Website Settings title prefix in front of every title; ours is built from the page's own title."""
	title = context.get("title") or titles.BUSINESS_NAME
	prefix = context.get("title_prefix")
	if prefix:
		title = title.removeprefix(f"{prefix} - ")
	if context.get("doctype") != "Blog Post":
		return titles.build_title(title)
	meta_title = context.get("meta_title")
	edited = meta_title and meta_title != title[: titles.TITLE_LIMIT]
	return titles.build_title(meta_title if edited else title, titles.BLOG_SUFFIX)


def get_absolute_image(path: str | None) -> str:
	path = path or DEFAULT_IMAGE
	return path if path.startswith("http") else get_url(path)


def get_social_tags(context, title: str, description: str, url: str) -> list[str]:
	is_post = context.get("doctype") == "Blog Post"
	image = get_absolute_image(context.get("og_image") or (context.get("meta_image") if is_post else None))
	pairs = [
		("property", "og:type", "article" if is_post else "website"),
		("property", "og:site_name", BUSINESS_NAME),
		("property", "og:locale", "en_ZA"),
		("property", "og:title", title),
		("property", "og:description", description),
		("property", "og:url", url),
		("property", "og:image", image),
		("name", "twitter:card", "summary_large_image"),
		("name", "twitter:title", title),
		("name", "twitter:description", description),
		("name", "twitter:image", image),
	]
	return [f'<meta {kind}="{name}" content="{escape_html(value)}">' for kind, name, value in pairs]


def get_canonical_url(context=None) -> str:
	request = getattr(frappe.local, "request", None)
	path = (context or {}).get("canonical_path") or (request.path if request else "/")
	page = frappe.utils.cint(frappe.form_dict.get("page"))
	# A later page of the blog list is its own address; the first page is the list itself
	return get_url(path) + (f"?page={page}" if page > 1 else "")


def to_script(data: dict | list) -> str:
	# A "</" inside the JSON would end the script tag early
	payload = json.dumps(data).replace("</", "<\\/")
	return f'<script type="application/ld+json">{payload}</script>'


def get_business(contact: dict, social_links: list[str]) -> dict:
	address = contact.get("address")
	data = {
		"@context": "https://schema.org",
		"@type": "LocalBusiness",
		"@id": get_url("/#business"),
		"name": BUSINESS_NAME,
		"url": get_url("/"),
		"logo": get_url(LOGO),
		"image": get_absolute_image(None),
		"telephone": get_international_phone(contact.get("phone")),
		"email": contact.get("email"),
		"address": get_postal_address(address),
		"priceRange": PRICE_RANGE,
		"areaServed": address
		and address.get("state")
		and {"@type": "AdministrativeArea", "name": address["state"]},
		"sameAs": social_links,
	}
	return {key: value for key, value in data.items() if value}


def get_postal_address(address: dict | None) -> dict | None:
	if not address:
		return None
	return {
		"@type": "PostalAddress",
		"streetAddress": address["address_line1"],
		"addressLocality": address["city"],
		"addressRegion": address["state"],
		"postalCode": address["pincode"],
		"addressCountry": get_country_code(address["country"]),
	}


def get_country_code(country: str | None) -> str | None:
	"""Google wants the two letter ISO code ("ZA"), not the name ERPNext keeps on the address."""
	code = frappe.db.get_value("Country", country, "code") if country else None
	return code.upper() if code else None


def get_rating_data() -> dict | None:
	"""Only the rating Google Places gave us, which the page shows too. Nothing is made up."""
	rating = google_rating.get_rating()
	if not rating or not rating.get("count"):
		return None
	return {
		"@type": "AggregateRating",
		"ratingValue": rating["rating"],
		"reviewCount": rating["count"],
		"bestRating": 5,
	}


def get_request_path() -> str:
	"""The path asked for. A background job, such as an emailed invoice's PDF, has no request: it is the home page."""
	request = getattr(frappe.local, "request", None)
	return request.path if request else "/"


def get_breadcrumbs(context, title: str) -> dict | None:
	if get_request_path().strip("/") == "":
		return None
	crumbs = [("Home", get_url("/"))]
	if context.get("doctype") == "Blog Post":
		category = context.get("category") or {}
		crumbs += [
			("Blog", get_url("/blog")),
			(category.get("title"), get_url("/" + category.get("route", ""))),
		]
	elif get_request_path().strip("/").startswith("blog/"):
		crumbs.append(("Blog", get_url("/blog")))
	crumbs.append((context.get("title") or title, get_canonical_url(context)))
	return {
		"@context": "https://schema.org",
		"@type": "BreadcrumbList",
		"itemListElement": [
			{"@type": "ListItem", "position": position, "name": name, "item": url}
			for position, (name, url) in enumerate(crumbs, start=1)
			if name
		],
	}


def get_article(context, description: str) -> dict:
	blogger = context.get("blogger_info") or {}
	published = context.get("published_on")
	return {
		"@context": "https://schema.org",
		"@type": "Article",
		"headline": context.get("title"),
		"description": description,
		"image": get_absolute_image(context.get("meta_image")),
		"datePublished": str(published) if published else None,
		"dateModified": str(context.get("modified") or published or "")[:10] or None,
		"author": {"@type": "Person", "name": blogger.get("full_name") or BUSINESS_NAME},
		"publisher": {"@id": get_url("/#business")},
		"mainEntityOfPage": get_canonical_url(),
	}


def get_head(context, contact: dict, social_links: list[str]) -> str:
	"""Everything for the page's <head> after the title: description, robots, canonical, cards, feed and data."""
	path = get_request_path()
	title, description, url = get_title(context), get_description(context), get_canonical_url(context)
	tags = [f'<meta name="description" content="{escape_html(description)}">']
	if context.get("is_error_page"):
		# An error page is not a page: no canonical (it would name whatever address asked first) and never indexed
		return "".join([*tags, '<meta name="robots" content="noindex, nofollow">'])
	if not is_indexable(path) or context.get("no_index"):
		tags.append('<meta name="robots" content="noindex, nofollow">')
	else:
		tags.append('<meta name="robots" content="index, follow, max-image-preview:large">')
	if context.get("canonical_path") or is_indexable(path):
		tags.append(f'<link rel="canonical" href="{escape_html(url)}">')
	tags += get_social_tags(context, title, description, url)
	tags.append(
		f'<link rel="alternate" type="application/rss+xml" title="{BUSINESS_NAME} blog" href="{get_url(FEED)}">'
	)
	business = get_business(contact, social_links)
	if path.strip("/") == "":
		business["aggregateRating"] = get_rating_data()
		business = {key: value for key, value in business.items() if value}
	tags.append(to_script(business))
	if context.get("doctype") == "Blog Post":
		tags.append(to_script(get_article(context, description)))
	tags += [to_script(data) for data in context.get("structured_data") or []]
	if breadcrumbs := get_breadcrumbs(context, title):
		tags.append(to_script(breadcrumbs))
	return "".join(tags)
