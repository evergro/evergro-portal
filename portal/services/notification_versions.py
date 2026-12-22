"""A notification keeps the name of the document it was written about. When that document was cancelled and amended, the
list shows the newest version, read when the list is read, so no stored row is rewritten (spec 053)."""

import re
from urllib.parse import parse_qs, urlparse

import frappe
from frappe import _
from frappe.utils import date_diff, getdate

from portal.services import amendments, billing_events, notification_events
from portal.services.billing_events import get_late_fee_amount

CHECKOUT_PATH = "/portal/account/payments/checkout"
QUOTE_PATH = re.compile(r"^/portal/quotes/([^/?#]+)$")


def refresh(row) -> dict:
	"""The row's link, title and body for the newest versions of the documents it is about."""
	values = {"link": row.link or "/portal", "title": row.subject or "", "body": row.email_content or ""}
	link = urlparse(values["link"])
	if link.path == CHECKOUT_PATH:
		return refresh_invoice(row, values, parse_qs(link.query).get("invoice", [""])[0])
	quote = QUOTE_PATH.match(link.path)
	if quote:
		return refresh_quote(row, values, quote.group(1))
	return values


def get_newer_version(doctype: str, name: str, customer: str | None) -> str:
	"""The newest version, only when it is the same customer's: a changed customer leaves the row as it was."""
	latest = amendments.get_latest_version(doctype, name)
	if latest != name and customer and frappe.db.get_value(doctype, latest, "customer") != customer:
		return name
	return latest


def refresh_invoice(row, values: dict, name: str) -> dict:
	customer = frappe.db.get_value("Sales Invoice", name, "customer")
	latest = get_newer_version("Sales Invoice", name, customer)
	if latest == name:
		return values
	invoice = frappe.db.get_value(
		"Sales Invoice", latest, ["name", "grand_total", "outstanding_amount", "due_date"], as_dict=True
	)
	values["link"] = notification_events.get_checkout_link(latest)
	fee = get_late_fee_amount(frappe.get_doc("Sales Invoice", latest))
	if row.type == "Invoice Issued":
		is_charged = notification_events.is_charged_to_card(frappe.get_doc("Sales Invoice", latest))
		values["body"] = notification_events.get_invoice_issued_text(
			invoice.name, invoice.grand_total, invoice.due_date, is_charged
		)
	elif row.type == "Payment Failed":
		values["body"] = billing_events.get_payment_failed_text(invoice.name, invoice.outstanding_amount)
	elif row.type == "Invoice Overdue" and fee:
		days = date_diff(getdate(row.creation), getdate(invoice.due_date))
		values["title"] = _("Late fee added")
		values["body"] = billing_events.get_late_fee_text(invoice.name, days, fee, invoice.grand_total)
	else:
		values["body"] = (values["body"] or "").replace(name, latest)
	return values


def refresh_quote(row, values: dict, name: str) -> dict:
	"""A Pre-pay row names the full price of the order; a quote amended by staff opens its newest version."""
	latest = amendments.get_latest_version("Quotation", name)
	values["link"] = f"/portal/quotes/{latest}"
	if row.type == "Pre-pay Lapsed" and row.document_type == "Sales Order":
		order = amendments.get_latest_version("Sales Order", row.document_name)
		total = frappe.db.get_value("Sales Order", order, "grand_total")
		values["body"] = billing_events.get_prepay_lapsed_text(latest, total)
	return values
