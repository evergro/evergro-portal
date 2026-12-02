"""The quote link page: a guest opens a submitted quote with Frappe's Document Share Key (spec 035).

The key is valid until the quote's valid-till date and is checked on every request. A wrong, missing or expired key,
or a quote that is not submitted, gives the same answer, so the link cannot be probed."""

import frappe
from frappe import _
from frappe.utils import flt, get_url, getdate, strip_html

from portal.services import offers

SHARE_KEY = "Document Share Key"
QUOTE_PATH = "/quote"
# A quote that was accepted on the page or turned into work in Desk
ACCEPTED_STATUSES = ("Ordered", "Partially Ordered")
PAYMENT_LOG = "Paystack Payment Log"


class InvalidQuoteLink(frappe.ValidationError):
	http_status_code = 404


def get_share_key(quotation) -> str:
	"""The quote's key, valid until its valid-till date. Safe to call again: the same key comes back."""
	return quotation.get_document_share_key(expires_on=quotation.valid_till)


def make_share_key(quotation, method=None) -> None:
	"""Quotation on_submit: the key exists before any email asks for it."""
	get_share_key(quotation)


def get_quote_link(quotation_name: str) -> str:
	"""The link for an email (a Jinja method, so the follow-up Notifications can call it)."""
	quotation = frappe.get_doc("Quotation", quotation_name)
	return get_url(
		f"{QUOTE_PATH}/{quotation.name}?key={get_share_key(quotation)}", allow_header_override=False
	)


def get_valid_quotation(name, key):
	"""The submitted quote the key opens, else InvalidQuoteLink with one message for every reason."""
	if not isinstance(name, str) or not isinstance(key, str) or not key or len(key) > 64 or len(name) > 140:
		raise_invalid()
	expires_on = frappe.db.get_value(
		SHARE_KEY,
		{"reference_doctype": "Quotation", "reference_docname": name, "key": key},
		"expires_on",
	)
	if not expires_on or getdate(expires_on) < getdate():
		raise_invalid()
	quotation = frappe.get_doc("Quotation", name)
	if quotation.docstatus != 1:
		raise_invalid()
	return quotation


def raise_invalid():
	frappe.throw(_("This link is not valid."), InvalidQuoteLink)


def get_shared_quote(name, key) -> dict:
	quotation = get_valid_quotation(name, key)
	return {
		"name": quotation.name,
		"date": str(quotation.transaction_date),
		"validTill": str(quotation.valid_till) if quotation.valid_till else None,
		"customerName": quotation.customer_name or quotation.party_name,
		"property": get_property_line(quotation.shipping_address_name),
		"lines": [serialize_line(row) for row in quotation.items],
		"total": flt(sum(row.amount for row in quotation.items if not row.get("custom_is_optional")), 2),
		"currency": quotation.currency,
		"terms": offers.get_terms(quotation.terms),
		"termsVersion": offers.get_terms_version(quotation.terms),
		"status": get_status(quotation),
		"depositUrl": get_open_deposit_url(quotation.name) if get_status(quotation) == "accepted" else None,
	}


def get_status(quotation) -> str:
	if quotation.status in ACCEPTED_STATUSES or quotation.get("custom_subscription"):
		return "accepted"
	if quotation.status != "Open":
		return "closed"
	return "open"


def get_property_line(address: str | None) -> str | None:
	if not address:
		return None
	line1, line2, city = frappe.db.get_value("Address", address, ["address_line1", "address_line2", "city"])
	return ", ".join(part for part in (line1, line2, city) if part)


def serialize_line(row) -> dict:
	return {
		"id": row.name,
		"description": strip_html(row.description or row.item_name or "").strip(),
		"qty": flt(row.qty),
		"amount": flt(row.amount, 2),
		"isOptional": bool(row.get("custom_is_optional")),
	}


def get_open_deposit_url(quotation: str) -> str | None:
	"""The checkout of an accepted quote's deposit that is not paid yet, so the link page can offer it again."""
	order = frappe.db.get_value(
		"Sales Order Item", {"prevdoc_docname": quotation, "docstatus": 1}, "parent", order_by="creation desc"
	)
	if not order:
		return None
	log = frappe.db.get_value(
		PAYMENT_LOG, {"linked_doctype": "Sales Order", "linked_docname": order, "status": "Pending"}, "name"
	)
	return f"/paystack-checkout/{log}" if log else None
