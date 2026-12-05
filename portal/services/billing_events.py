"""The money and card notifications (spec 049 Phase B): a quote sent, a card saved, a card that failed or expires soon,
an overdue invoice, paused visits and a referral reward. frappe_paystack's own documents are hooked from the portal's
hooks, so that app is not changed (Decision 9). Each goes through `notify`, one per login, kind and record."""

import frappe
from frappe import _
from frappe.utils import add_months, date_diff, flt, getdate

from portal.services import quote_link, referrals
from portal.services.customer_notifications import get_customer_users, notify
from portal.services.notification_events import get_checkout_link, get_money

CARD = "Paystack Customer Authorization"
CARD_LINK = "/portal/account/payments/card"
SERVICE_PAUSED_TAG = "Service Paused"


def send_quote_sent(quotation, method=None) -> None:
	"""Quotation on_submit, after its share key is made: a quote for a customer who has a portal login."""
	if quotation.quotation_to != "Customer" or not get_customer_users(quotation.party_name):
		return
	notify(
		quotation.party_name,
		"Quote Sent",
		_("Quote sent"),
		_("Your custom quote {0} is ready. Accept it to start your plan.").format(quotation.name),
		f"{quote_link.QUOTE_PATH}/{quotation.name}?key={quote_link.get_share_key(quotation)}",
		("Quotation", quotation.name),
	)


def get_card_text(card) -> str:
	brand = (card.get("brand") or card.get("card_type") or _("card")).strip().title()
	return _("{0} ending {1}").format(brand, card.get("last4")) if card.get("last4") else _("your card")


def send_card_saved(card, method=None) -> None:
	"""A card saved after a payment or the R1 card check (owner, item 3: the card check says "Card saved")."""
	if not card.customer or not card.active:
		return
	notify(
		card.customer,
		"Card Saved",
		_("Card saved"),
		_("Your {0} is saved for automatic payments.").format(get_card_text(card)),
		CARD_LINK,
		(CARD, card.name),
	)


def send_payment_failed(log, method=None) -> None:
	"""Paystack Payment Log on_change: a saved card's charge for an invoice turned Failed. A checkout the customer is
	looking at has no saved card on its log, and shows its own error, so it gets no row."""
	if log.status != "Failed" or log.linked_doctype != "Sales Invoice" or not log.customer_authorization:
		return
	invoice = get_invoice(log.linked_docname)
	if not invoice:
		return
	notify(
		invoice.customer,
		"Payment Failed",
		_("Payment failed"),
		_("Your card was declined for {0} ({1}). Update your card to avoid a late fee.").format(
			invoice.name, get_money(log.amount or invoice.grand_total)
		),
		get_checkout_link(invoice.name),
		("Paystack Payment Log", log.name),
	)


def get_invoice(name: str):
	return frappe.db.get_value(
		"Sales Invoice", name, ["name", "customer", "grand_total", "due_date"], as_dict=True
	)


def send_invoice_overdue(dunning, method=None) -> None:
	"""Dunning on_submit: frappe_paystack's reminders on days 3, 7 and 14; the third carries the late fee."""
	invoice = next((row.sales_invoice for row in dunning.overdue_payments if row.sales_invoice), None)
	if not invoice:
		return
	days = date_diff(getdate(dunning.posting_date), getdate(get_invoice(invoice).due_date))
	if flt(dunning.dunning_fee):
		title = _("Late fee added")
		body = _(
			"{0} is {1} days overdue, so a late fee of {2} applies. Pay now to keep your visits going."
		).format(invoice, days, get_money(dunning.dunning_fee))
	else:
		title = _("Invoice {0} days overdue").format(days)
		body = _("{0} for {1} is {2} days overdue. Pay now to stay on track.").format(
			invoice, get_money(dunning.total_outstanding), days
		)
	notify(
		dunning.customer,
		"Invoice Overdue",
		title,
		body,
		get_checkout_link(invoice),
		("Dunning", dunning.name),
	)


def send_service_paused(tag_link, method=None) -> None:
	"""Tag Link after_insert: frappe_paystack tags a Customer Service Paused. Each pause is a new Tag Link."""
	if tag_link.tag != SERVICE_PAUSED_TAG or tag_link.document_type != "Customer":
		return
	notify(
		tag_link.document_name,
		"Service Paused",
		_("Service paused"),
		_("An invoice is overdue, so your visits are paused until it is paid."),
		"/portal/account/payments/checkout",
		("Tag Link", tag_link.name),
	)


def send_cards_expiring() -> None:
	"""Daily: an active card that expires at the end of next month, once per card (Decision 11)."""
	month = add_months(getdate(), 1)
	for card in frappe.get_all(
		CARD,
		filters={"active": 1, "customer": ["is", "set"]},
		fields=["name", "customer", "brand", "card_type", "last4", "exp_month", "exp_year"],
	):
		if (frappe.utils.cint(card.exp_month), frappe.utils.cint(card.exp_year)) == (month.month, month.year):
			notify(
				card.customer,
				"Card Expiring",
				_("Card expiring soon"),
				_("Your {0} expires at the end of {1}. Add a new card to avoid a failed payment.").format(
					get_card_text(card), month.strftime("%B")
				),
				CARD_LINK,
				(CARD, card.name),
			)


def send_referral_reward(invoice, method=None) -> None:
	"""Sales Invoice on_submit: a referrer's plan invoice that carries the referral discount (Decision 12)."""
	if invoice.is_return or not invoice.get("subscription") or not flt(invoice.discount_amount):
		return
	if not referrals.get_discount_percent(invoice.customer):
		return
	plan_discount = flt(
		frappe.db.get_value("Subscription", invoice.subscription, "additional_discount_amount")
	)
	amount = min(flt(invoice.discount_amount), plan_discount)
	if amount <= 0:
		return
	notify(
		invoice.customer,
		"Referral Reward",
		_("Reward earned"),
		_("Your referral discount took {0} off {1}.").format(get_money(amount), invoice.name),
		"/portal/account/refer",
		("Sales Invoice", invoice.name),
	)
