"""The welcome (spec 061, Decision 8): the portal login, the first visit, the terms and the referral link.

It cannot be a Notification, because its body holds a one-time set-password link that is redacted from the stored
Communication. It goes through the same route as the Portal Invite. It is sent once, when a customer with a plan has
both a saved card and a payment, whichever of the two comes last. Only a customer whose first Subscription was made
on or after **Welcome customers from** in Evergro Portal Settings gets it, so an existing customer never does."""

from urllib.parse import urlencode

import frappe
from frappe import _
from frappe.utils import formatdate, getdate

from portal.services import billing_day, message_blocks, message_whatsapp, referrals, rollout
from portal.services.customer_notifications import get_customer_users

TEMPLATE = "Welcome"
CARD = "Paystack Customer Authorization"


def get_first_visit_date(customer: str) -> str:
	"""The next visit as 'Tuesday 5 May', or words that promise a date soon when none is booked yet."""
	date = frappe.db.get_value(
		"Service Visit",
		{"customer": customer, "status": "Upcoming"},
		"scheduled_date",
		order_by="scheduled_date asc",
	)
	return formatdate(date, "EEEE d MMMM") if date else None


def get_first_visit_text(customer: str) -> str:
	"""A sentence that reads whether or not a visit is booked yet."""
	date = get_first_visit_date(customer)
	if not date:
		return _("We will message you the date of your first visit")
	return _("Your first visit is on {0}").format(date)


def send_welcome(user, customer: str) -> None:
	"""Email the customer's login the welcome, with a new set-password link, recorded on the Customer."""
	rollout.send_invite(
		user,
		customer,
		TEMPLATE,
		{
			"first_visit": get_first_visit_text(customer),
			"place": message_blocks.get_place_word(
				frappe.db.get_value("Customer", customer, "customer_group")
			),
			"first_visit_date": get_first_visit_date(customer),
			"billing_day": get_billing_day_text(customer),
			"login_url": get_login_url(user.email),
			"referral_link": message_blocks.get_referral_link(customer),
			"referral_percent": frappe.utils.cint(referrals.get_percent_per_friend()),
			"referral_cap": frappe.utils.cint(
				frappe.db.get_single_value(message_blocks.SETTINGS, "referral_percent_cap")
			),
			"security_line": message_blocks.get_security_line("standard"),
		},
	)


def get_login_url(email: str) -> str:
	"""The login page with the email filled in and the login link ready to send: a link in the welcome would expire
	in 15 minutes, long before the customer reads it, so the page sends a fresh one when they press the button."""
	query = urlencode({"link": 1, "email": email, "redirect-to": "/portal"})
	return message_blocks.get_portal_link(f"/login?{query}")


def get_billing_day_text(customer: str) -> str:
	"""'15th', or 'last day of the month', to follow 'on the'."""
	day = billing_day.get_billing_day(customer)
	if not day:
		return _("billing day")
	if day >= billing_day.END_OF_MONTH:
		return _("last day of the month")
	suffix = "th" if 10 <= day % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
	return f"{day}{suffix}"


def has_card_and_payment(customer: str) -> bool:
	has_card = frappe.db.exists(CARD, {"customer": customer, "active": 1})
	has_payment = frappe.db.exists(
		"Payment Entry", {"party_type": "Customer", "party": customer, "docstatus": 1}
	)
	return bool(has_card and has_payment)


def has_plan(customer: str) -> bool:
	return bool(
		frappe.db.exists(
			"Subscription", {"party_type": "Customer", "party": customer, "status": ["!=", "Cancelled"]}
		)
	)


def get_first_plan_date(customer: str):
	"""When the customer's first Subscription was made, cancelled ones included."""
	return frappe.db.get_value(
		"Subscription",
		{"party_type": "Customer", "party": customer},
		"creation",
		order_by="creation asc",
	)


def is_new_customer(customer: str) -> bool:
	"""False without a date in the settings: nobody is welcomed by mistake."""
	welcome_from = frappe.get_single(message_blocks.SETTINGS).welcome_from_date
	first_plan = get_first_plan_date(customer)
	return bool(welcome_from and first_plan and getdate(first_plan) >= getdate(welcome_from))


def is_welcome_due(customer: str) -> bool:
	subject = frappe.db.get_value("Email Template", TEMPLATE, "subject")
	was_sent = frappe.db.exists(
		"Communication",
		{"reference_doctype": "Customer", "reference_name": customer, "subject": subject},
	)
	return (
		not was_sent and is_new_customer(customer) and has_plan(customer) and has_card_and_payment(customer)
	)


def get_whatsapp_text(customer: str) -> str:
	"""The welcome WhatsApp's sentence. It says nothing about billing while the customer has no billing day."""
	text = _("{0}.").format(get_first_visit_text(customer))
	if not billing_day.get_billing_day(customer):
		return text
	return _("{0} Your plan is billed on the {1}.").format(text, get_billing_day_text(customer))


def send_welcome_to_customer(customer: str) -> bool:
	"""Welcome the customer's first login by email and WhatsApp, once. False when it is not time or there is no login."""
	users = get_customer_users(customer)
	if not users or not is_welcome_due(customer):
		return False
	user = frappe.get_doc("User", users[0])
	send_welcome(user, customer)
	message_whatsapp.send_to_user(
		"Welcome",
		user.name,
		get_whatsapp_text(customer),
		message_blocks.get_portal_link(),
		("Customer", customer),
	)
	return True


def send_without_blocking(customer: str) -> None:
	"""A welcome that fails is logged, and never undoes the card or the payment that triggered it."""
	try:
		send_welcome_to_customer(customer)
	except Exception:
		frappe.log_error(title="Welcome failed", message=f"Customer {customer}\n{frappe.get_traceback()}")


def welcome_after_card(authorization, method=None) -> None:
	"""Paystack Customer Authorization after_insert."""
	send_without_blocking(authorization.customer)


def welcome_after_payment(payment, method=None) -> None:
	"""Payment Entry on_submit."""
	if payment.party_type == "Customer":
		send_without_blocking(payment.party)
