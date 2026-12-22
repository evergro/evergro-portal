"""The money and card notifications (spec 049 Phase B): a quote sent, a card saved, a card that failed or expires soon,
an overdue invoice, paused visits and a referral reward. frappe_paystack's own documents are hooked from the portal's
hooks, so that app is not changed (Decision 9). Each goes through `notify`, one per login, kind and record."""

from urllib.parse import urlparse

import frappe
from frappe import _
from frappe.utils import add_months, date_diff, flt, getdate, nowdate
from frappe_paystack.utils.late_fee_amendment import get_late_fee_amount

from portal.services import offer_subscription, quote_link, referrals, visit_hold
from portal.services.customer_notifications import get_customer_users, notify
from portal.services.notification_events import get_amount, get_checkout_link, get_money
from portal.services.notifications import is_message_allowed

CARD = "Paystack Customer Authorization"
CARD_LINK = "/portal/account/payments/card"
SERVICE_PAUSED_TAG = "Service Paused"
PREPAY_LAPSED = "Pre-pay Discount Lapsed"
# The Notification's Method: nothing else is called by this name
PREPAY_LAPSED_METHOD = "portal_prepay_lapsed"


def send_quote_sent(quotation, method=None) -> None:
	"""Quotation on_submit, after its share key is made: a quote for a customer who has a portal login."""
	# An upgrade quote is opened by the customer who just asked for it (spec 065)
	if getattr(quotation.flags, "is_upgrade_quote", False):
		return
	if quotation.quotation_to != "Customer" or not get_customer_users(quotation.party_name):
		return
	is_plan = any(offer_subscription.is_package(row.item_code) for row in quotation.get("items") or [])
	message = (
		_("Quote {0} is ready. Accept it to start your plan.")
		if is_plan
		else _("Quote {0} is ready. Accept it to book the work.")
	)
	notify(
		quotation.party_name,
		"Quote Sent",
		_("Your quote is ready"),
		message.format(quotation.name),
		f"/portal/quotes/{quotation.name}",
		("Quotation", quotation.name),
	)


def send_prepay_lapsed(order, quotation) -> bool:
	"""The order that replaced an unpaid Pre-pay order (spec 050): the portal notification, and the email of the
	Notification **Pre-pay Discount Lapsed** where the customer takes invoice emails. True when the email was made."""
	link = f"/portal/quotes/{quotation.name}"
	if quotation.quotation_to != "Customer":
		# A Lead's quote has no portal address, only its key
		link = "{0.path}?{0.query}".format(urlparse(quote_link.get_quote_link(quotation.name)))
	notify(
		order.customer,
		"Pre-pay Lapsed",
		_("Pre-pay discount lapsed"),
		get_prepay_lapsed_text(quotation.name, order.grand_total),
		link,
		("Sales Order", order.name),
	)
	if not order.contact_email:
		# Saved, because the Notification reads the order again
		email = frappe.db.get_value("Customer", order.customer, "email_id")
		order.db_set("contact_email", email, update_modified=False)
	is_due = is_message_allowed(order.customer, "email", "invoices") and bool(order.contact_email)
	if not is_due or not frappe.db.get_value("Notification", PREPAY_LAPSED, "enabled"):
		return False
	order.run_method(PREPAY_LAPSED_METHOD)
	return True


def get_prepay_lapsed_text(quotation: str, total) -> str:
	return _(
		"Your Pre-pay discount on quote {0} has lapsed. You can still pay the full price of {1}."
	).format(quotation, get_money(total))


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
		get_payment_failed_text(invoice.name, log.amount or invoice.grand_total),
		get_checkout_link(invoice.name),
		("Paystack Payment Log", log.name),
	)


def get_payment_failed_text(name: str, amount) -> str:
	return _("Your card was declined for invoice {0} ({1}). Please pay now or add another card.").format(
		name, get_money(amount)
	)


def get_late_fee_text(name: str, days: int, fee, total) -> str:
	"""The late fee on its own, then what the whole invoice now comes to."""
	return _("Invoice {0} is {1} days overdue, so we added a late fee of {2}. It now comes to {3}.").format(
		name, days, get_money(fee), get_money(total)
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
		body = _("Invoice {0} is {1} days overdue, so we added a late fee of {2}.").format(
			invoice, days, get_money(dunning.dunning_fee)
		)
	else:
		title = _("Invoice {0} days overdue").format(days)
		body = _("Invoice {0} ({1}) is {2} days overdue. Please pay it now.").format(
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


def send_late_fee_added(invoice, method=None) -> None:
	"""Sales Invoice on_submit: frappe_paystack amended an unpaid invoice with a Late Fee line (spec 053). The fee and
	the new total are in the text, and the link opens the amended invoice."""
	fee = get_late_fee_amount(invoice) if invoice.get("amended_from") else 0
	if not fee:
		return
	days = date_diff(getdate(nowdate()), getdate(invoice.due_date))
	notify(
		invoice.customer,
		"Invoice Overdue",
		_("Late fee added"),
		get_late_fee_text(invoice.name, days, fee, invoice.outstanding_amount or invoice.grand_total),
		get_checkout_link(invoice.name),
		("Sales Invoice", invoice.name),
	)


def send_service_paused(tag_link, method=None) -> None:
	"""Tag Link after_insert: frappe_paystack tags a Customer Service Paused. Each pause is a new Tag Link."""
	if tag_link.tag != SERVICE_PAUSED_TAG or tag_link.document_type != "Customer":
		return
	# Say the visits are on hold only when they really are (spec 069)
	is_held = visit_hold.is_held(tag_link.document_name)
	notify(
		tag_link.document_name,
		"Service Paused",
		_("Visits on hold") if is_held else _("Payment overdue"),
		_("An invoice is overdue, so your visits are on hold until it is paid.")
		if is_held
		else _("An invoice is overdue. Please pay it as soon as you can."),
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
	if invoice.is_return or invoice.get("amended_from") or not invoice.get("subscription"):
		return
	if not flt(invoice.discount_amount) or not referrals.get_discount_percent(invoice.customer):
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
