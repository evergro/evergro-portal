"""Accepting a quote on the quote link page (spec 035 Decisions 5, 6 and 9).

A quote with a package line starts the subscription through spec 028's code and invites the customer to the portal.
Any other quote becomes a standard Sales Order without the unticked optional lines, and the customer pays a deposit
through frappe_paystack's checkout. Every write runs in the request's one transaction: a failure leaves nothing."""

from urllib.parse import urlparse

import frappe
from erpnext.selling.doctype.quotation.quotation import _make_customer, _make_sales_order
from frappe import _
from frappe.utils import add_days, cint, flt, now_datetime, nowdate
from frappe_paystack.api import make_payment_link_for_owner

from portal.services import (
	offer_subscription,
	offers,
	once_off_order,
	plan_upgrade,
	quote_choices,
	quote_link,
	quote_pricing,
	rollout,
)
from portal.services.area_pricing import SETTINGS

MAX_NAME = 140
DEPOSIT, PREPAY = "deposit", "prepay"


class QuoteNotAcceptable(frappe.ValidationError):
	pass


def accept(
	name, key, accepted_by, optional_lines: list, terms_version, payment: str = DEPOSIT, choices=None
) -> dict:
	quotation = quote_link.get_valid_quotation(name, key)
	return accept_quotation(quotation, accepted_by, optional_lines, terms_version, payment, choices)


def accept_quotation(
	quotation, accepted_by, optional_lines: list, terms_version, payment=DEPOSIT, choices=None
) -> dict:
	"""The caller has already checked who may accept this quote: the share key, or the session's customer."""
	if payment not in (DEPOSIT, PREPAY):
		frappe.throw(_("Choose a deposit or Pre-pay."), QuoteNotAcceptable)
	# Locks the quote, so two taps or two people cannot accept it twice
	frappe.db.get_value("Quotation", quotation.name, "status", for_update=True)
	quotation.reload()
	accepted_by = get_valid_name(accepted_by)
	if quote_link.get_status(quotation) != "open":
		frappe.throw(_("This quote was already accepted or is closed."), QuoteNotAcceptable)
	# A quote with no terms has no version, and the page sends an empty one
	if (terms_version or "") != (offers.get_terms_version(quotation.terms) or ""):
		frappe.throw(_("The terms of this quote changed. Open the link again."), QuoteNotAcceptable)
	ticked = get_ticked_rows(quotation, optional_lines)
	# The plan comes from the options stored on the quote, never from a price or a line the browser sends
	chosen = quote_choices.get_chosen(quotation, choices)
	with once_off_order.as_system_user():
		customer = _make_customer(quotation.name, ignore_permissions=True)
		customer_name = customer.name if customer else quotation.party_name
		rows = [
			row
			for row in quote_choices.get_kept_rows(quotation, chosen)
			if not row.get("custom_is_optional") or row.name in ticked
		]
		if any(offer_subscription.is_package(row.item_code) for row in rows):
			result = start_subscription(quotation, customer_name, rows)
		else:
			result = make_sales_order(quotation, rows, payment)
		quote_choices.keep_chosen(quotation, chosen)
	add_acceptance_comment(quotation, accepted_by, ticked, terms_version, chosen)
	return result


def get_valid_name(accepted_by) -> str:
	accepted_by = (accepted_by or "").strip() if isinstance(accepted_by, str) else ""
	if not accepted_by or len(accepted_by) > MAX_NAME:
		frappe.throw(_("Type your full name to accept the quote."), QuoteNotAcceptable)
	return accepted_by


def get_ticked_rows(quotation, optional_lines: list) -> set[str]:
	optional = {row.name for row in quotation.items if row.get("custom_is_optional")}
	ticked = set(optional_lines) if isinstance(optional_lines, list) else set()
	if not ticked <= optional:
		frappe.throw(_("Choose only the optional extras on this quote."), QuoteNotAcceptable)
	return ticked


def start_subscription(quotation, customer: str, rows) -> dict:
	"""Spec 028's subscription from the accepted lines, starting on the zone's next open day, and the portal invite."""
	if not quotation.shipping_address_name:
		frappe.throw(_("This quote has no property. Please call us to accept it."), QuoteNotAcceptable)
	address = quotation.shipping_address_name
	running = plan_upgrade.get_running_plan(customer, address)
	if running:
		return plan_upgrade.accept(running, quotation, rows)
	start_date = offer_subscription.get_start_dates(address, 1)[0]
	lines = [{"item_code": row.item_code, "qty": row.qty} for row in rows]
	result = offer_subscription.make_subscription(
		customer, address, lines, start_date, ignore_permissions=True
	)
	frappe.db.set_value("Quotation", quotation.name, "custom_subscription", result["subscription"])
	once_off = [get_order_line(row) for row in rows if row.item_code in result["onceOff"]]
	if once_off:
		once_off_order.make_order(customer, address, once_off, start_date)
	invite = invite_to_portal(customer)
	return {"next": "invite", "startDate": str(start_date), "isInvited": invite == rollout.OUTCOME_INVITED}


def get_order_line(row) -> dict:
	return {"item_code": row.item_code, "qty": row.qty, "rate": row.rate, "description": row.description}


def invite_to_portal(customer: str) -> str | None:
	"""Spec 017's invite: a login and one email with a set-password link. A customer with a login keeps it."""
	rows = rollout.get_rollout_rows([customer])
	return rollout.invite_customer(customer, rows[0] if rows else None, resend=False)["outcome"]


def make_sales_order(quotation, rows, payment: str) -> dict:
	"""ERPNext's own Sales Order from the quote, without the unticked optional lines, and the checkout of the deposit or
	of the whole amount (Pre-pay, spec 050)."""
	keep = {row.name for row in rows}
	order = _make_sales_order(quotation.name, ignore_permissions=True)
	order.items = [item for item in order.items if item.quotation_item in keep]
	delivery_date = add_days(nowdate(), cint(frappe.db.get_single_value(SETTINGS, "first_visit_lead_days")))
	order.delivery_date = delivery_date
	for item in order.items:
		item.delivery_date = delivery_date
	if payment == PREPAY:
		add_prepay_discount(order)
		# Marks the order as Pre-pay and starts the days it has to be paid in
		order.custom_prepay_accepted_on = nowdate()
	order.insert(ignore_permissions=True)
	order.submit()
	# The unticked extras were declined, not still owed: the quote is Ordered, not Partially Ordered (decisions)
	frappe.db.set_value("Quotation", quotation.name, "status", "Ordered")
	# The Notification "Quote Accepted" listens for this method, once the quote says Ordered (spec 061)
	frappe.get_doc("Quotation", quotation.name).run_method("portal_quote_accepted")
	amount = flt(order.grand_total, 2) if payment == PREPAY else get_deposit_amount(order)
	url = make_payment_link_for_owner(order, amount) if amount > 0 else ""
	return {
		"next": "deposit" if url else "done",
		"deposit": amount,
		"url": urlparse(url).path if url else None,
	}


def add_prepay_discount(order) -> None:
	"""ERPNext's own additional discount, only when the order is above the minimum."""
	order.run_method("calculate_taxes_and_totals")
	if not quote_pricing.has_prepay_discount(flt(order.grand_total)):
		frappe.throw(_("Pre-pay is not offered for this amount."), QuoteNotAcceptable)
	order.apply_discount_on = "Grand Total"
	order.additional_discount_percentage = quote_pricing.get_setting("prepay_discount_percent")


def get_deposit_amount(order) -> float:
	return quote_pricing.get_amount_due_to_accept(flt(order.grand_total))


def add_acceptance_comment(
	quotation, accepted_by: str, ticked: set[str], terms_version, chosen: list[str] | None = None
) -> None:
	extras = [row.description or row.item_name for row in quotation.items if row.name in ticked]
	text = _(
		"Accepted on the quote link page by {0} at {1}. Optional extras ticked: {2}. Terms version: {3}. Plan: {4}."
	).format(
		frappe.bold(accepted_by),
		now_datetime().strftime("%Y-%m-%d %H:%M"),
		", ".join(frappe.utils.strip_html(extra) for extra in extras) or _("none"),
		terms_version or _("no terms"),
		", ".join(chosen or []) or _("not a choice"),
	)
	quotation.add_comment("Comment", text)
