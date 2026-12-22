"""A picture of each property's front from Google Street View, or the satellite view where there is none (spec 023)."""

import hashlib

import frappe
import requests
from frappe.utils import flt

FILE_PREFIX = "property-front-"
GOOGLE = "https://maps.googleapis.com/maps/api"
IMAGE_SIZE = "640x400"
TIMEOUT_SECONDS = 15


def get_location(address) -> str | None:
	"""The verified pin, else the address text, which Google geocodes itself."""
	if address.get("custom_lawn_verified") and (
		address.get("custom_latitude") or address.get("custom_longitude")
	):
		return f"{flt(address.custom_latitude):.6f},{flt(address.custom_longitude):.6f}"
	parts = [address.get(field) for field in ("address_line1", "address_line2", "city", "pincode", "country")]
	return ", ".join(part.strip() for part in parts if part and part.strip()) or None


def get_file_name(location: str) -> str:
	return f"{FILE_PREFIX}{hashlib.sha1(location.encode()).hexdigest()[:12]}.jpg"


def is_front_image(image_url: str | None) -> bool:
	return bool(image_url) and image_url.rsplit("/", 1)[-1].startswith(FILE_PREFIX)


def needs_new_image(address) -> bool:
	"""Empty or an older front image for another location. A photo someone added is never replaced. Only a customer's
	property gets one: a lead's (an offer or waitlist request) costs no Google call (spec 027 Decision 9)."""
	if not any(link.link_doctype == "Customer" for link in address.get("links") or []):
		return False
	location = get_location(address)
	if not location or not frappe.conf.get("google_maps_api_key"):
		return False
	if address.image and not is_front_image(address.image):
		return False
	return not address.image or get_file_name(location) not in address.image


def queue_front_image(address, method=None) -> None:
	if needs_new_image(address):
		frappe.enqueue(
			"portal.services.front_image.refresh_front_image",
			queue="short",
			address=address.name,
			enqueue_after_commit=True,
		)


def refresh_front_image(address: str) -> None:
	doc = frappe.get_doc("Address", address)
	if not needs_new_image(doc):
		return
	location = get_location(doc)
	try:
		content = get_image(location)
	except requests.RequestException as error:
		# The error's own text holds the address and the Maps key, so only its kind is kept
		frappe.log_error(
			title="Front image not fetched",
			message=type(error).__name__,
			reference_doctype="Address",
			reference_name=address,
		)
		return
	save_image(doc, get_file_name(location), content)


def get_image(location: str) -> bytes:
	key = frappe.conf.get("google_maps_api_key")
	if has_street_view(location, key):
		return fetch(
			f"{GOOGLE}/streetview",
			{
				"location": location,
				"size": IMAGE_SIZE,
				"source": "outdoor",
				"return_error_code": "true",
				"key": key,
			},
		)
	return fetch(
		f"{GOOGLE}/staticmap",
		{"center": location, "zoom": 19, "size": IMAGE_SIZE, "maptype": "satellite", "key": key},
	)


def has_street_view(location: str, key: str) -> bool:
	"""The metadata call is free and says whether a panorama exists near the location."""
	response = requests.get(
		f"{GOOGLE}/streetview/metadata",
		params={"location": location, "source": "outdoor", "key": key},
		timeout=TIMEOUT_SECONDS,
	)
	response.raise_for_status()
	status = response.json().get("status")
	if status in ("REQUEST_DENIED", "OVER_QUERY_LIMIT", "INVALID_REQUEST"):
		raise requests.RequestException(f"Street View metadata: {status}")
	return status == "OK"


def fetch(url: str, params: dict) -> bytes:
	response = requests.get(url, params=params, timeout=TIMEOUT_SECONDS)
	response.raise_for_status()
	if not response.headers.get("Content-Type", "").startswith("image/"):
		raise requests.RequestException(f"Not an image from {url}")
	return response.content


def save_image(address, file_name: str, content: bytes) -> None:
	old_image = address.image
	file = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": file_name,
			"attached_to_doctype": "Address",
			"attached_to_name": address.name,
			"attached_to_field": "image",
			"is_private": 1,
			"content": content,
		}
	).insert(ignore_permissions=True)
	frappe.db.set_value("Address", address.name, "image", file.file_url, update_modified=False)
	if is_front_image(old_image):
		for name in frappe.get_all(
			"File",
			filters={
				"attached_to_doctype": "Address",
				"attached_to_name": address.name,
				"file_url": old_image,
			},
			pluck="name",
		):
			frappe.delete_doc("File", name, ignore_permissions=True)
