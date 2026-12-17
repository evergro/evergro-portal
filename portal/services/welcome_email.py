"""The welcome email (spec 061, Decision 8): the portal login, the first visit, the terms and the referral link.

It cannot be a Notification, because its body holds a one-time set-password link that is redacted from the stored
Communication. It goes through the same route as the Portal Invite. Nothing calls it yet: the phase that sends the
welcome after the first card and payment wires it."""

import frappe
from frappe import _
from frappe.utils import formatdate

from portal.services import message_blocks, referrals, rollout

TEMPLATE = "Welcome"


def get_first_visit_text(customer: str) -> str:
	date = frappe.db.get_value(
		"Service Visit",
		{"customer": customer, "status": "Upcoming"},
		"scheduled_date",
		order_by="scheduled_date asc",
	)
	if not date:
		return _("We will message you the date of your first visit soon")
	return _("Your first visit is on {0}").format(formatdate(date, "EEEE d MMMM"))


def send_welcome(user, customer: str) -> None:
	"""Email the customer's login the welcome, with a new set-password link, recorded on the Customer."""
	rollout.send_invite(
		user,
		customer,
		TEMPLATE,
		{
			"first_visit": get_first_visit_text(customer),
			"referral_link": message_blocks.get_referral_link(customer),
			"referral_percent": frappe.utils.cint(referrals.get_percent_per_friend()),
			"security_line": message_blocks.get_security_line("standard"),
		},
	)
