"""The quote link page: a guest opens a submitted quote with Frappe's Document Share Key (spec 035).

The key is valid until the quote's valid-till date and is checked on every request. A wrong, missing or expired key,
or a quote that is not submitted, gives the same answer, so the link cannot be probed. An expired key still opens a quote
whose Pre-pay discount lapsed while the full price is unpaid (spec 050); such a quote is accepted, so only paying is
left."""

from urllib.parse import urlencode

import frappe
from frappe import _
from frappe.utils import cint, flt, get_url, getdate, strip_html

from portal.services import (
	before_after,
	offer_pricing,
	offer_subscription,
	offers,
	package_options,
	prepay_balance,
	pricing,
	quote_choices,
	quote_pricing,
	quote_print,
)

SHARE_KEY = "Document Share Key"
QUOTE_PATH = "/quote"
# Replied is an open quote whose customer has answered us: the follow-ups stop, all else stays (spec 068)
OPEN_STATUSES = ("Open", "Replied")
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


def delete_share_keys(quotation, method=None) -> None:
	"""Quotation on_trash. Frappe gives the next quote the name of a deleted last one, so an old key must not outlive it."""
	frappe.db.delete(SHARE_KEY, {"reference_doctype": "Quotation", "reference_docname": quotation.name})


def get_quote_path(quotation_name: str) -> str:
	"""The address of the quote page without the site's host, for the portal's own button."""
	quotation = frappe.get_doc("Quotation", quotation_name)
	return f"{QUOTE_PATH}/{quotation.name}?key={get_share_key(quotation)}"


def get_quote_link(quotation_name: str) -> str:
	"""The link for an email (a Jinja method, so the follow-up Notifications can call it)."""
	return get_url(get_quote_path(quotation_name), allow_header_override=False)


def get_valid_quotation(name, key):
	"""The submitted quote the key opens, else InvalidQuoteLink with one message for every reason."""
	if not isinstance(name, str) or not isinstance(key, str) or not key or len(key) > 64 or len(name) > 140:
		raise_invalid()
	row = frappe.db.get_value(
		SHARE_KEY,
		{"reference_doctype": "Quotation", "reference_docname": name, "key": key},
		["expires_on", "creation"],
		as_dict=True,
	)
	expires_on = row.expires_on if row else None
	if not expires_on:
		raise_invalid()
	# A key made before this quote existed belongs to an earlier quote that had the same name
	if row.creation < frappe.db.get_value("Quotation", name, "creation"):
		raise_invalid()
	if getdate(expires_on) < getdate() and not prepay_balance.get_lapsed_order(name):
		raise_invalid()
	quotation = frappe.get_doc("Quotation", name)
	if quotation.docstatus != 1:
		raise_invalid()
	return quotation


def raise_invalid():
	frappe.throw(_("This link is not valid."), InvalidQuoteLink)


def get_shared_quote(name, key) -> dict:
	return serialize_quote(get_valid_quotation(name, key))


def serialize_quote(quotation) -> dict:
	"""The page's payload, for the guest link and for the customer inside the portal (spec 050)."""
	status = get_status(quotation)
	package = next((row for row in quotation.items if offer_subscription.is_package(row.item_code)), None)
	is_plan = package is not None
	balance = prepay_balance.get_balance(quotation.name) if status == "accepted" else None
	visits = offer_subscription.get_line_visits(package.item_code, package.qty) if package else None
	lines = get_shown_lines(quotation, status, visits)
	return {
		"name": quotation.name,
		"date": str(quotation.transaction_date),
		"validTill": str(quotation.valid_till) if quotation.valid_till else None,
		"customerName": quotation.customer_name or quotation.party_name,
		"acceptName": get_contact_name(quotation),
		"property": get_property_line(quotation.shipping_address_name),
		"kind": "plan" if is_plan else "once",
		"isUpgrade": is_plan and is_upgrade(quotation),
		"lines": lines,
		"total": flt(
			sum(line["amount"] for line in lines if not line["isOptional"] and line["isCounted"]), 2
		),
		"choices": quote_choices.get_choices(quotation) if status == "open" else [],
		"currency": quotation.currency,
		"terms": offers.get_terms(quotation.terms),
		"termsVersion": offers.get_terms_version(quotation.terms),
		"status": status,
		"canReopen": status == "declined" and not is_expired(quotation),
		"depositUrl": get_open_deposit_url(quotation.name)
		if status == "accepted" and balance is None
		else None,
		"lapsedBalance": balance,
		# The PDF is opened with the share key, which has run out once the quote has
		"pdfUrl": None if balance is not None and is_expired(quotation) else get_pdf_url(quotation),
		**quote_pricing.get_payment_terms(),
	}


def is_upgrade(quotation) -> bool:
	"""An open quote of a property that already has a running plan changes that plan (spec 065)."""
	if (
		quotation.status not in OPEN_STATUSES
		or quotation.get("custom_subscription")
		or quotation.quotation_to != "Customer"
	):
		return False
	from portal.services import plan_upgrade

	address = quotation.shipping_address_name
	return bool(address and plan_upgrade.get_running_plan(quotation.party_name, address))


def get_quote_kind(quotation_name: str) -> str:
	"""A Jinja method: "plan", "upgrade" (of a running plan) or "once", which decides what happens after accepting."""
	quotation = frappe.get_doc("Quotation", quotation_name)
	if not any(offer_subscription.is_package(row.item_code) for row in quotation.items):
		return "once"
	return "upgrade" if is_upgrade(quotation) else "plan"


def get_shown_lines(quotation, status: str, visits: int | None) -> list[dict]:
	"""An open quote offers every extra. After that only the extras that were added show, as part of the quote
	(spec 052)."""
	rows = quote_choices.get_counted_rows(quotation, status)
	if status == "open":
		return [serialize_line(row, visits) for row in rows]
	added = get_added_rows(quotation) if status == "accepted" else set()
	return [
		{**serialize_line(row, visits), "isOptional": False}
		for row in rows
		if not row.get("custom_is_optional") or row.name in added
	]


def get_added_rows(quotation) -> set[str]:
	"""The quote rows that were taken: those on its Sales Order, and for a monthly plan those its Subscription bills
	or its once-off order delivers on the first visit day."""
	rows = set(
		frappe.get_all(
			"Sales Order Item",
			filters={"prevdoc_docname": quotation.name, "docstatus": 1},
			pluck="quotation_item",
		)
	)
	if quotation.get("custom_subscription"):
		items = get_subscribed_items(quotation)
		rows |= {row.name for row in quotation.items if row.item_code in items}
	return rows


def get_subscribed_items(quotation) -> set[str]:
	subscription = frappe.get_doc("Subscription", quotation.custom_subscription)
	plans = [row.plan for row in subscription.plans]
	items = set(frappe.get_all("Subscription Plan", filters={"name": ["in", plans or [""]]}, pluck="item"))
	orders = frappe.get_all(
		"Sales Order",
		filters={
			"customer": subscription.party,
			"shipping_address_name": subscription.custom_service_address,
			"delivery_date": subscription.start_date,
			"docstatus": 1,
		},
		pluck="name",
	)
	once_off = frappe.get_all(
		"Sales Order Item", filters={"parent": ["in", orders or [""]]}, pluck="item_code"
	)
	return items | set(once_off)


def get_contact_name(quotation) -> str:
	return (quotation.contact_display or "").strip() or quotation.customer_name or quotation.party_name


def get_status(quotation) -> str:
	if quotation.status in ACCEPTED_STATUSES or quotation.get("custom_subscription"):
		return "accepted"
	if quotation.status == "Lost":
		return "declined"
	if quotation.status not in OPEN_STATUSES or is_expired(quotation):
		return "closed"
	return "open"


def is_expired(quotation) -> bool:
	return bool(quotation.valid_till) and getdate(quotation.valid_till) < getdate()


def get_pdf_url(quotation) -> str:
	query = urlencode(
		{
			"doctype": "Quotation",
			"name": quotation.name,
			"format": quote_print.PRINT_FORMAT,
			"key": get_share_key(quotation),
		}
	)
	return f"/api/method/frappe.utils.print_format.download_pdf?{query}"


def get_property_line(address: str | None) -> str | None:
	if not address:
		return None
	line1, line2, city = frappe.db.get_value("Address", address, ["address_line1", "address_line2", "city"])
	return ", ".join(part for part in (line1, line2, city) if part)


def serialize_line(row, visits: int | None) -> dict:
	name = (row.item_name or row.item_code or "").strip()
	description = strip_html(row.description or "").strip()
	if offer_subscription.is_package(row.item_code):
		# The package reads as the plan the customer buys, and its frequency follows the visits on the line (spec 060)
		line_visits = offer_subscription.get_line_visits(row.item_code, row.qty)
		frequency = offer_pricing.get_frequency_for_visits(line_visits)
		if frequency:
			definition = package_options.get_definition(row.item_code)
			if definition != row.item_code:
				name = frappe.get_cached_value("Item", definition, "item_name")
			# A business package keeps its own name: "Standard Property Maintenance - Weekly"
			if package_options.is_hand_priced(row.item_code):
				name = frappe.get_cached_value("Item", row.item_code, "item_name")
			else:
				name = offer_pricing.get_package_name(name, frequency)
			description = _("{0} visits a month").format(line_visits)
	elif offer_subscription.is_add_on(row.item_code):
		name = offer_pricing.ADD_ON_SUFFIX.sub("", name)
		description = (
			offer_pricing.get_plain_description(frappe.db.get_value("Item", row.item_code, "description"))
			or description
		)
	# In a plan quote every line is billed by the month except a once-off add-on, the rule the subscription uses
	is_monthly = visits is not None and not offer_subscription.is_once_off_add_on(
		row.item_code, offer_subscription.get_plan(row.item_code, visits)
	)
	return {
		"id": row.name,
		"name": name or description,
		"description": "" if description == name else description,
		"qty": flt(row.qty),
		"amount": flt(row.amount, 2),
		"isOptional": bool(row.get("custom_is_optional")),
		"choice": quote_choices.get_option(row),
		"isCounted": quote_choices.is_counted(row),
		"frequency": "monthly" if is_monthly else "once",
		"beforeAfter": before_after.get_before_after(row.item_code),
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
