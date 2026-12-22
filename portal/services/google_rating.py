"""Evergro's Google rating on our public pages (spec 039).

A daily job asks Google Places (New) for the rating of the default Company's place and keeps it in the Redis cache for
26 hours. Pages read the cache only, so a guest never makes us call Google. With no place ID, no key or an error, the
cache stays empty and the pages show no rating. The place ID is the switch: until billing is on (spec 038) it stays
empty on production, and the e2e seed fills the cache on dev."""

import json

import frappe
import requests
from frappe.utils import add_days, cint, flt, getdate, nowdate

CACHE_KEY = "portal:google_rating"
ERROR_TITLE = "Google rating not refreshed"
CACHE_SECONDS = 26 * 60 * 60
# The last good answer is also kept in the database, because `bench clear-cache` and a migrate empty the cache and the
# rating then vanished until the next daily job (spec 041). Older than this, it is not shown
STORED_KEY = "portal_google_rating"
STORED_DAYS = 3
PLACES_URL = "https://places.googleapis.com/v1/places/{place_id}"
FIELD_MASK = "rating,userRatingCount,reviews,googleMapsUri"
SHOWN_REVIEWS = 3
GOOD_RATING = 4
TIMEOUT_SECONDS = 10


def get_place_id() -> str | None:
	company = frappe.defaults.get_global_default("company")
	return frappe.db.get_value("Company", company, "custom_google_place_id") if company else None


def refresh() -> None:
	"""Daily job. Nothing to do without a place ID or a key."""
	place_id, key = get_place_id(), frappe.conf.get("google_maps_api_key")
	if not place_id or not key:
		return
	try:
		place = fetch_place(place_id, key)
	except (requests.RequestException, ValueError):
		log_error_once_a_day()
		return
	rating = get_rating_from_place(place)
	frappe.cache.set_value(CACHE_KEY, rating, expires_in_sec=CACHE_SECONDS)
	frappe.db.set_global(STORED_KEY, json.dumps({"on": nowdate(), "rating": rating}))


def fetch_place(place_id: str, key: str) -> dict:
	response = requests.get(
		PLACES_URL.format(place_id=place_id),
		headers={"X-Goog-Api-Key": key, "X-Goog-FieldMask": FIELD_MASK},
		timeout=TIMEOUT_SECONDS,
	)
	response.raise_for_status()
	return response.json()


def log_error_once_a_day() -> None:
	if frappe.db.exists("Error Log", {"method": ERROR_TITLE, "creation": (">=", nowdate())}):
		return
	# Without the local values, which hold the Maps key
	frappe.log_error(title=ERROR_TITLE, message=frappe.get_traceback())


def get_rating_from_place(place: dict) -> dict | None:
	"""The full rating and count, and up to three 4 and 5 star reviews with text, newest first (Decisions 4 and 5)."""
	if not place.get("rating"):
		return None
	reviews = [review for review in place.get("reviews") or [] if is_quoted(review)]
	reviews.sort(key=lambda review: review.get("publishTime") or "", reverse=True)
	return {
		"rating": round(flt(place["rating"]), 1),
		"count": cint(place.get("userRatingCount")),
		"url": place.get("googleMapsUri"),
		"reviews": [serialize_review(review) for review in reviews[:SHOWN_REVIEWS]],
	}


def is_quoted(review: dict) -> bool:
	return cint(review.get("rating")) >= GOOD_RATING and bool(get_text(review))


def get_text(review: dict) -> str:
	return ((review.get("text") or {}).get("text") or "").strip()


def serialize_review(review: dict) -> dict:
	author = review.get("authorAttribution") or {}
	return {
		"author": author.get("displayName") or "",
		"photo": author.get("photoUri"),
		"rating": cint(review.get("rating")),
		"text": get_text(review),
		"when": review.get("relativePublishTimeDescription") or "",
	}


def get_rating() -> dict | None:
	"""From the cache, else the stored copy of the last refresh: never calls Google."""
	cached = frappe.cache.get_value(CACHE_KEY)
	if cached is not None:
		return cached
	rating = get_stored_rating()
	if rating:
		frappe.cache.set_value(CACHE_KEY, rating, expires_in_sec=CACHE_SECONDS)
	return rating


def get_stored_rating() -> dict | None:
	stored = json.loads(frappe.db.get_global(STORED_KEY) or "{}")
	if not stored.get("on") or getdate(stored["on"]) < getdate(add_days(nowdate(), -STORED_DAYS)):
		return None
	return stored.get("rating")


def clear() -> None:
	"""No rating anywhere, as on a site without a place ID."""
	frappe.cache.delete_value(CACHE_KEY)
	frappe.db.set_global(STORED_KEY, "")
