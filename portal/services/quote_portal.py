"""Quotes inside the portal, for the customer they are addressed to, and the Home card (spec 050)."""

import frappe
from frappe import _
from frappe.utils import flt, nowdate

from portal.services import prepay_balance, quote_accept, quote_decline, quote_link

DISMISSED = "portal_quote_card_{0}"


def get_owned_quotation(customer: str, name):
	"""A submitted quote addressed to this customer. Any other name is refused the same way."""
	owned = isinstance(name, str) and frappe.db.exists(
		"Quotation", {"name": name, "quotation_to": "Customer", "party_name": customer, "docstatus": 1}
	)
	if not owned:
		frappe.throw(_("This quote is not available."), frappe.PermissionError)
	return frappe.get_doc("Quotation", name)


def get_quote(customer: str, name) -> dict:
	data = quote_link.serialize_quote(get_owned_quotation(customer, name))
	# Inside the portal we know who is looking, who may not be the quote's contact
	return {**data, "acceptName": frappe.utils.get_fullname(frappe.session.user)}


def accept(customer: str, name, accepted_by, optional_lines, terms_version, payment, choices=None) -> dict:
	quotation = get_owned_quotation(customer, name)
	return quote_accept.accept_quotation(
		quotation, accepted_by, optional_lines, terms_version, payment, choices
	)


def pay(customer: str, name) -> dict:
	return prepay_balance.pay(get_owned_quotation(customer, name).name)


def decline(customer: str, name, reason, note=None) -> dict:
	quotation = get_owned_quotation(customer, name)
	quote_decline.decline(quotation, reason, note)
	return get_quote(customer, name)


def reopen(customer: str, name) -> dict:
	quote_decline.reopen(get_owned_quotation(customer, name))
	return get_quote(customer, name)


def get_dismissed_key(name: str) -> str:
	return frappe.scrub(DISMISSED.format(name))


def dismiss_card(customer: str, name) -> None:
	get_owned_quotation(customer, name)
	frappe.defaults.set_user_default(get_dismissed_key(name), "1", frappe.session.user)


def get_required_total(name: str) -> float:
	"""Without the optional extras, as the page shows it before any is added."""
	rows = frappe.get_all(
		"Quotation Item",
		filters={"parent": name, "custom_is_optional": 0},
		fields=["amount", "custom_choice_group", "custom_is_recommended"],
	)
	# Only the recommended plan counts until the customer picks another (spec 061)
	return flt(sum(row.amount for row in rows if not row.custom_choice_group or row.custom_is_recommended), 2)


def get_open_quote_card(customer: str) -> dict | None:
	"""The newest open quote the person has not closed on Home."""
	rows = frappe.get_all(
		"Quotation",
		filters={
			"quotation_to": "Customer",
			"party_name": customer,
			"docstatus": 1,
			"status": ["in", quote_link.OPEN_STATUSES],
			# An accepted monthly quote stays Open and carries its Subscription (spec 052)
			"custom_subscription": ["is", "not set"],
			"valid_till": [">=", nowdate()],
		},
		fields=["name", "valid_till"],
		order_by="creation desc",
		limit=20,
	)
	for row in rows:
		is_dismissed = frappe.defaults.get_user_default(get_dismissed_key(row.name), frappe.session.user)
		if not is_dismissed:
			return {"id": row.name, "total": get_required_total(row.name), "validTill": str(row.valid_till)}
	return None
