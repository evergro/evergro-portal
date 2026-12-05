"""What the customer is told, and when (spec 044 Phase 3). Each event writes its notification through
`customer_notifications.notify`, which keeps it to one per login and record and pushes it where the settings allow."""

import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate

from portal.services import member_offers, offers, referrals
from portal.services.customer_notifications import get_customer_users, notify
from portal.services.properties import get_property_text
from portal.services.serializers import RANGE_DASH, format_time, get_team_text, get_visit_date_text

VISIT = "Service Visit"


def get_money(amount) -> str:
	""" "R1 250,00", as the portal's screens write rand (spec 040). A no-break space keeps it on one line on a phone."""
	whole, cents = f"{flt(amount):,.2f}".split(".")
	return f"R{whole.replace(',', chr(0xA0))},{cents}"


def get_team(visit) -> str:
	first_names = [
		(member.employee_name or "").split(" ")[0] for member in visit.crew if member.employee_name
	]
	return get_team_text(first_names) or _("Your Evergro crew")


def send_visit_reminders() -> None:
	"""The evening before (cron 17:00): every Upcoming visit tomorrow."""
	tomorrow = add_days(getdate(), 1)
	for name in frappe.get_all(
		VISIT, filters={"status": "Upcoming", "scheduled_date": tomorrow}, pluck="name"
	):
		send_visit_reminder(frappe.get_doc(VISIT, name))


def send_visit_reminder(visit) -> None:
	window = RANGE_DASH.join(
		part for part in (format_time(visit.window_start), format_time(visit.window_end)) if part
	)
	when = get_visit_date_text(getdate(visit.scheduled_date)) + (f", {window}" if window else "")
	place = get_property_text(visit.address)
	body = (
		_("{0} arrive {1}").format(get_team(visit), when)
		+ (_(" at {0}").format(place) if place else "")
		+ "."
	)
	notify(
		visit.customer,
		"Visit Tomorrow",
		_("We're coming tomorrow"),
		body,
		f"/portal/schedule/{visit.name}",
		(VISIT, visit.name),
	)


def send_visit_done(visit, method=None) -> None:
	"""Service Visit on_update: when it becomes Completed. A second save adds nothing (one per visit)."""
	before = visit.get_doc_before_save()
	if visit.status != "Completed" or (before and before.status == "Completed"):
		return
	finish = format_time(visit.finish_time)
	body = (
		_("{0} finished at {1}.").format(get_team(visit), finish)
		if finish
		else _("{0} finished your visit.").format(get_team(visit))
	)
	if visit.before_photo or visit.after_photo:
		body += " " + _("See the before and after photos.")
	notify(
		visit.customer,
		"Visit Done",
		_("Visit completed"),
		body,
		f"/portal/schedule/{visit.name}",
		(VISIT, visit.name),
	)


def get_checkout_link(invoice: str) -> str:
	"""The portal's own checkout for one invoice (spec 049 Decision 4): Pay now, and Update card, since paying with a new
	card saves it."""
	return f"/portal/account/payments/checkout?invoice={invoice}"


def send_invoice_issued(invoice, method=None) -> None:
	"""Sales Invoice on_submit: a customer's invoice, never a credit note."""
	if invoice.is_return or not get_customer_users(invoice.customer):
		return
	month = getdate(invoice.get("from_date") or invoice.posting_date).strftime("%B")
	body = _("Your {0} invoice is ready. Total {1}, due {2}.").format(
		month, get_money(invoice.grand_total), get_visit_date_text(getdate(invoice.due_date))
	)
	notify(
		invoice.customer,
		"Invoice Issued",
		_("Invoice ready"),
		body,
		get_checkout_link(invoice.name),
		("Sales Invoice", invoice.name),
	)


def send_payment_received(payment, method=None) -> None:
	"""Payment Entry on_submit: money a customer paid towards an invoice. A card check pays none (Decision 16)."""
	if payment.payment_type != "Receive" or payment.party_type != "Customer":
		return
	if not any(row.reference_doctype == "Sales Invoice" for row in payment.references):
		return
	notify(
		payment.party,
		"Payment Received",
		_("Payment received"),
		_("Thank you. We received {0}.").format(get_money(payment.paid_amount)),
		"/portal/account/payments/transactions",
		("Payment Entry", payment.name),
	)


def send_member_offers() -> None:
	"""Daily: each running offer for existing clients, once to each client who wants to hear about promotions."""
	for campaign in member_offers.get_running_campaigns():
		values = frappe.db.get_value("Campaign", campaign, offers.FIELDS, as_dict=True)
		title = values.custom_headline or values.campaign_name or campaign
		body = (
			values.custom_offer_text
			or offers.get_campaign_reward_label(values)
			or _("Open the portal to see it.")
		)
		for customer in get_existing_clients():
			if member_offers.has_promotions_on(customer):
				notify(
					customer,
					"Member Offer",
					title,
					frappe.utils.strip_html(body),
					"/portal",
					("Campaign", campaign),
				)


def get_existing_clients() -> list[str]:
	return frappe.get_all(
		"Subscription",
		filters={"party_type": "Customer", "status": ["in", referrals.LIVE_SUBSCRIPTION_STATUSES]},
		pluck="party",
		distinct=True,
	)


def send_referral_added(referral, method=None) -> None:
	"""Customer Referral after_insert: a friend used the customer's link."""
	percent = referrals.get_friend_percent(referral)
	notify(
		referral.referrer,
		"Referral Added",
		_("{0} used your link").format(referral.referred_name or _("A friend")),
		_("You get {0}% off once they have an active plan.").format(frappe.utils.cint(percent))
		if percent
		else _("We'll let you know when they have an active plan."),
		"/portal/account/refer",
		("Customer Referral", referral.name),
	)


def send_referrals_active() -> None:
	"""Daily, after the referral sync: each friend who is now Active, once."""
	for referrer in frappe.get_all("Customer Referral", pluck="referrer", distinct=True):
		send_referrer_friends_active(referrer)


def send_referrer_friends_active(referrer: str) -> None:
	for referral in referrals.get_referrals(referrer):
		if referrals.get_friend_status(referral) != "Active":
			continue
		notify(
			referrer,
			"Referral Active",
			_("{0} is now a client").format(referral.get("referred_name") or _("Your friend")),
			_("Your referral discount is now {0}%.").format(
				frappe.utils.cint(referrals.get_discount_percent(referrer))
			),
			"/portal/account/refer",
			("Customer Referral", referral.get("name")),
		)
