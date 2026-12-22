"""Readable names for new Customers, leads and addresses (spec 022). Existing records are never renamed."""

import re
import unicodedata

import frappe
from frappe.model.naming import append_number_if_name_exists

STREET_NUMBER = re.compile(r"\d+")
CODE_DIGITS = re.compile(r"^([A-Z]{2})(\d{4})([A-Z]{2})$")
# A name holds 140 characters, less room for the "-1" of a clash
MAX_ADDRESS_NAME = 134


def get_letters(text: str) -> str:
	plain = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
	return "".join(character for character in plain.upper() if "A" <= character <= "Z")


def get_name_letters(name: str, is_company: bool) -> str:
	words = [get_letters(word) for word in (name or "").split()]
	words = [word for word in words if word]
	if not is_company and len(words) > 1:
		return words[0][0] + words[-1][0]
	return "".join(words)[:2]


def get_street_digits(address_line1: str) -> str:
	match = STREET_NUMBER.search(address_line1 or "")
	return (match.group() if match else "")[-4:].zfill(4)


def get_code(name: str, is_company: bool, address_line1: str, city: str) -> str | None:
	"""The owner's customer code, like FN5235SV. None when the name or the city gives too few letters."""
	name_letters = get_name_letters(name, is_company)
	city_letters = get_letters(city)[:2]
	if len(name_letters) < 2 or len(city_letters) < 2:
		return None
	return f"{name_letters}{get_street_digits(address_line1)}{city_letters}"


def get_free_code(code: str, is_taken) -> str:
	"""On a clash the digits go up by one until the code is free."""
	prefix, digits, suffix = CODE_DIGITS.match(code).groups()
	number = int(digits)
	for _attempt in range(10000):
		candidate = f"{prefix}{number:04d}{suffix}"
		if not is_taken(candidate):
			return candidate
		number = (number + 1) % 10000
	frappe.throw(frappe._("Every code like {0} is taken.").format(code))


def get_free_name(doctype: str, prefix: str, code: str | None) -> str | None:
	if not code:
		return None
	return prefix + get_free_code(code, lambda candidate: frappe.db.exists(doctype, prefix + candidate))


def get_lead_address(lead: str | None):
	"""The street and city of the first Address linked to the Lead, for the code of the Customer made from it."""
	if not lead:
		return frappe._dict()
	address = frappe.db.get_value(
		"Dynamic Link", {"parenttype": "Address", "link_doctype": "Lead", "link_name": lead}, "parent"
	)
	return frappe.db.get_value("Address", address, ["address_line1", "city"], as_dict=True) or frappe._dict()


def name_customer(customer, method=None) -> None:
	address = get_lead_address(customer.get("lead_name"))
	code = get_code(
		customer.customer_name,
		customer.customer_type == "Company",
		customer.get("address_line1") or address.get("address_line1"),
		customer.get("city") or address.get("city"),
	)
	customer.name = get_free_name("Customer", "", code) or customer.name


def name_lead(lead, method=None) -> None:
	is_company = not lead.first_name and bool(lead.company_name)
	name = lead.company_name if is_company else f"{lead.first_name or ''} {lead.last_name or ''}"
	code = get_code(name, is_company, lead.get("address_line1"), lead.city)
	lead.name = get_free_name("Lead", "LD-", code) or lead.name


def name_address(address, method=None) -> None:
	customer = next((link.link_name for link in address.links if link.link_doctype == "Customer"), None)
	line = (address.address_line1 or "").strip()
	if not customer or not line:
		return
	# A long street or customer name would not fit the name column, and the sign-up would fail
	name = f"{line} - {customer}"[:MAX_ADDRESS_NAME].rstrip()
	address.name = append_number_if_name_exists("Address", name)
