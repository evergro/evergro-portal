"""The "what happens next" card on Home (spec 061, Phase 7): enquiry, quote, sign-up, first visit, first invoice.

Every step is read from the customer's records each time, never stored, so it cannot drift. Once the first invoice is
paid the journey is over and the card goes away."""

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

from portal.services.serializers import get_visit_date_text

DONE, CURRENT, UPCOMING = "done", "current", "upcoming"
LIVE_STATUSES = ("Active", "Unpaid", "Past Due Date", "Trialling")


def get_timeline(customer: str) -> list[dict] | None:
	"""Five steps with a state each, or None when the whole journey is done."""
	steps = [
		get_enquiry_step(customer),
		get_quote_step(customer),
		get_sign_up_step(customer),
		get_first_visit_step(customer),
		get_first_invoice_step(customer),
	]
	if all(step["state"] == DONE for step in steps):
		return None
	first_open = next(step for step in steps if step["state"] != DONE)
	first_open["state"] = CURRENT
	return steps


def make_step(step_id: str, label: str, is_done: bool, detail: str, link: str | None = None) -> dict:
	return {
		"id": step_id,
		"label": label,
		"detail": detail,
		"state": DONE if is_done else UPCOMING,
		"link": link,
	}


def get_enquiry_step(customer: str) -> dict:
	return make_step("enquiry", _("You asked about a plan"), True, _("We have your details."))


def get_open_quote(customer: str) -> str | None:
	return frappe.db.get_value(
		"Quotation",
		{
			"quotation_to": "Customer",
			"party_name": customer,
			"docstatus": 1,
			"status": "Open",
			"custom_subscription": ["is", "not set"],
			"valid_till": [">=", nowdate()],
		},
		"name",
		order_by="creation desc",
	)


def has_plan(customer: str) -> bool:
	return bool(
		frappe.db.exists(
			"Subscription", {"party_type": "Customer", "party": customer, "status": ["in", LIVE_STATUSES]}
		)
	)


def get_quote_step(customer: str) -> dict:
	"""Done once a plan exists, whether it came from a quote or from the offer page's price."""
	if has_plan(customer):
		return make_step("quote", _("You have your price"), True, _("Your plan and price are agreed."))
	quote = get_open_quote(customer)
	if quote:
		return make_step(
			"quote",
			_("Your quote is ready"),
			False,
			_("Look it over and accept it."),
			f"/portal/quotes/{quote}",
		)
	return make_step("quote", _("We send you a price"), False, _("We send it as soon as we have measured."))


def get_sign_up_step(customer: str) -> dict:
	if has_plan(customer):
		return make_step("signUp", _("You are signed up"), True, _("Your plan is active."))
	return make_step("signUp", _("Start your plan"), False, _("Accept the quote and add a card."))


def get_first_visit_step(customer: str) -> dict:
	if frappe.db.exists("Service Visit", {"customer": customer, "status": "Completed"}):
		return make_step("firstVisit", _("First visit done"), True, _("Your crew has been."))
	date = frappe.db.get_value(
		"Service Visit",
		{"customer": customer, "status": "Upcoming", "scheduled_date": [">=", nowdate()]},
		"scheduled_date",
		order_by="scheduled_date asc",
	)
	if date:
		return make_step(
			"firstVisit", _("Your first visit"), False, get_visit_date_text(getdate(date)), "/portal/schedule"
		)
	return make_step("firstVisit", _("Your first visit"), False, _("We message you the date."))


def get_first_invoice_step(customer: str) -> dict:
	"""Done when an invoice has been paid; an unpaid one is the step to act on."""
	invoices = frappe.get_all(
		"Sales Invoice",
		filters={"customer": customer, "docstatus": 1, "is_return": 0},
		fields=["name", "outstanding_amount", "due_date"],
		order_by="posting_date asc, creation asc",
		limit=1,
	)
	if not invoices:
		return make_step(
			"firstInvoice", _("Your first invoice"), False, _("It comes after your first month.")
		)
	invoice = invoices[0]
	if not invoice.outstanding_amount:
		return make_step("firstInvoice", _("First invoice paid"), True, _("Thank you."))
	return make_step(
		"firstInvoice",
		_("Your first invoice"),
		False,
		_("Due {0}.").format(get_visit_date_text(getdate(invoice.due_date))),
		"/portal/account/payments",
	)
