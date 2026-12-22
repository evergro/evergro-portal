from urllib.parse import urlparse

import frappe
from frappe import _
from frappe.utils import flt
from frappe_paystack.api import make_card_check_link, make_payment_link_for_owner

from portal.services import sign_up_chase
from portal.services.serializers import (
	serialize_invoice_transaction,
	serialize_payment_card,
	serialize_payment_transaction,
)

AUTHORIZATION = "Paystack Customer Authorization"
SETTINGS = "Evergro Portal Settings"
# Never authorization_code: it charges the card, so it stays inside frappe_paystack.
CARD_FIELDS = ["brand", "card_type", "last4", "exp_month", "exp_year"]


def get_payment_method(customer: str) -> dict | None:
	"""The customer's one card: the default active card, else the newest active one."""
	cards = frappe.get_all(
		AUTHORIZATION,
		filters={"customer": customer, "active": 1},
		fields=CARD_FIELDS,
		order_by="custom_default desc, creation desc",
		limit=1,
	)
	return serialize_payment_card(cards[0]) if cards else None


def list_transactions(customer: str) -> list[dict]:
	"""Submitted invoices and received payments, newest first."""
	invoices = frappe.get_all(
		"Sales Invoice",
		filters={"customer": customer, "docstatus": 1, "is_return": 0},
		fields=["name", "posting_date", "grand_total", "rounded_total", "outstanding_amount", "due_date"],
	)
	payments = frappe.get_all(
		"Payment Entry",
		filters={"party_type": "Customer", "party": customer, "docstatus": 1, "payment_type": "Receive"},
		fields=["name", "posting_date", "paid_amount"],
	)
	rows = [(row.posting_date, row.name, serialize_invoice_transaction(row)) for row in invoices]
	rows += [(row.posting_date, row.name, serialize_payment_transaction(row)) for row in payments]
	return [transaction for _date, _name, transaction in sorted(rows, key=lambda row: row[:2], reverse=True)]


def assert_submitted_invoice(invoice: str) -> None:
	# A draft or cancelled invoice is not one the customer was sent, so it looks missing.
	if frappe.db.get_value("Sales Invoice", invoice, "docstatus") != 1:
		frappe.throw(_("Not found"), frappe.DoesNotExistError)


def send_invoice_pdf(invoice: str) -> None:
	"""Answer the request with the invoice as a PDF, in the Sales Invoice default print format."""
	assert_submitted_invoice(invoice)
	frappe.local.response.filename = f"{invoice}.pdf"
	frappe.local.response.filecontent = frappe.get_print("Sales Invoice", invoice, as_pdf=True)
	frappe.local.response.type = "pdf"


class InvoiceAlreadyPaid(frappe.ValidationError):
	pass


def start_invoice_payment(invoice: str) -> dict:
	"""The checkout page for the whole outstanding amount. An open one is reused, so a double tap makes one."""
	assert_submitted_invoice(invoice)
	doc = frappe.get_doc("Sales Invoice", invoice)
	if flt(doc.outstanding_amount) <= 0:
		frappe.throw(_("This invoice is already paid."), InvoiceAlreadyPaid)
	url = make_payment_link_for_owner(doc)
	# Empty when Paystack had already taken the money and the payment was booked just now
	if not url:
		frappe.throw(_("This invoice is already paid."), InvoiceAlreadyPaid)
	# A path, not the full URL, so the portal can show it in a same-origin frame. The invoice is the newest version
	# of the one asked for (spec 053), so the page can say which one it is paying.
	return {"url": urlparse(url).path, "invoice": invoice}


def start_card_update(customer: str) -> dict:
	"""The card check checkout that proves and saves a new card. An open one is reused."""
	if sign_up_chase.is_cancelled(customer):
		frappe.throw(_("Your sign-up was cancelled. Choose Start again first."), frappe.ValidationError)
	amount = flt(frappe.get_single(SETTINGS).card_check_amount)
	company = frappe.defaults.get_global_default("company")
	return {"url": make_card_check_link(customer, company, amount), "amount": amount}


def keep_one_card(card, method=None) -> None:
	"""A card saved or switched on becomes the customer's one card: the default, and every other one off."""
	if not (card.active and card.customer):
		return
	frappe.db.set_value(AUTHORIZATION, card.name, "custom_default", 1, update_modified=False)
	others = frappe.get_all(
		AUTHORIZATION,
		filters={"customer": card.customer, "name": ["!=", card.name], "active": 1},
		pluck="name",
	)
	for name in others:
		frappe.db.set_value(AUTHORIZATION, name, {"active": 0, "custom_default": 0}, update_modified=False)
