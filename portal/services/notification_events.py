"""What the customer is told, and when (spec 044 Phase 3). Each event writes its notification through
`customer_notifications.notify`, which keeps it to one per login and record and pushes it where the settings allow."""

import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate, to_timedelta

from portal.services import amendments, member_offers, offers, referrals, visit_progress
from portal.services.customer_notifications import get_customer_users, notify
from portal.services.properties import get_property_text
from portal.services.serializers import RANGE_DASH, format_time, get_team_text, get_visit_date_text

VISIT = "Service Visit"


def get_money(amount) -> str:
	""" "R1 250,00", as the portal's screens write rand (spec 040). A no-break space keeps it on one line on a phone."""
	whole, cents = f"{flt(amount):,.2f}".split(".")
	return f"R{whole.replace(',', chr(0xA0))},{cents}"


def get_amount(amount) -> str:
	"""The number alone, for a WhatsApp template that already prints the R."""
	return get_money(amount)[1:]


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


def get_window_text(start: str, end: str) -> str:
	if start and end:
		return _("between {0} and {1}").format(start, end)
	return start or end


def send_visit_reminder(visit) -> None:
	window = get_window_text(format_time(visit.window_start), format_time(visit.window_end))
	place = get_property_text(visit.address)
	body = (
		_("Your visit is tomorrow")
		+ (f", {window}" if window else "")
		+ (_(", at {0}").format(place) if place else "")
		+ ". "
		+ _("Please make sure the crew can get in.")
	)
	notify(
		visit.customer,
		"Visit Tomorrow",
		_("Visit tomorrow"),
		body,
		f"/portal/schedule/{visit.name}",
		(VISIT, visit.name),
	)


def get_day_part(window_start) -> str:
	if not window_start:
		return _("day")
	return _("afternoon") if to_timedelta(window_start).total_seconds() >= 12 * 3600 else _("morning")


def send_visit_done(visit, method=None) -> None:
	"""Service Visit on_update: when it becomes Completed. A second save adds nothing (one per visit). An old visit
	closed late says nothing, so filing a batch sends no burst (spec 072)."""
	before = visit.get_doc_before_save()
	if visit.status != "Completed" or (before and before.status == "Completed"):
		return
	if not visit_progress.is_recent(visit):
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
		_("Visit done"),
		body,
		f"/portal/schedule/{visit.name}",
		(VISIT, visit.name),
	)


def get_checkout_link(invoice: str) -> str:
	"""The portal's own checkout for one invoice (spec 049 Decision 4): Pay now, and Update card, since paying with a new
	card saves it. Always the newest version of the invoice (spec 053)."""
	return (
		f"/portal/account/payments/checkout?invoice={amendments.get_latest_version('Sales Invoice', invoice)}"
	)


def get_invoice_issued_text(name: str, total, due_date, is_charged: bool = False) -> str:
	"""Someone whose saved card we charge must not be asked to pay, or they pay twice."""
	text = (
		_("Invoice {0} for {1} is ready. We charge your saved card on {2}, so there is nothing to do.")
		if is_charged
		else _("Invoice {0} for {1} is ready. Please pay by {2}.")
	)
	return text.format(name, get_money(total), get_visit_date_text(getdate(due_date)))


def is_charged_to_card(invoice) -> bool:
	from frappe_paystack.utils.customer_emails import is_collected_by_saved_card

	return is_collected_by_saved_card(invoice)


def send_invoice_issued(invoice, method=None) -> None:
	"""Sales Invoice on_submit: a customer's invoice, never a credit note and never an amendment: the customer was told
	of the invoice it replaces, and the old notification opens the newest one (spec 053)."""
	# A free once-off order (a member offer's free clean-up, spec 049) bills R0: nothing to tell
	if invoice.is_return or invoice.get("amended_from"):
		return
	if not flt(invoice.grand_total) or not get_customer_users(invoice.customer):
		return
	notify(
		invoice.customer,
		"Invoice Issued",
		_("Invoice issued"),
		get_invoice_issued_text(
			invoice.name, invoice.grand_total, invoice.due_date, is_charged_to_card(invoice)
		),
		get_checkout_link(invoice.name),
		("Sales Invoice", invoice.name),
	)


def send_payment_received(payment, method=None) -> None:
	"""Payment Entry on_submit: money a customer paid towards an invoice. A card check pays none (Decision 16)."""
	if payment.payment_type != "Receive" or payment.party_type != "Customer":
		return
	if not any(row.reference_doctype == "Sales Invoice" for row in payment.references):
		return
	invoice = next(
		row.reference_name for row in payment.references if row.reference_doctype == "Sales Invoice"
	)
	notify(
		payment.party,
		"Payment Received",
		_("Payment received"),
		_("Thank you. We have your payment of {0} for invoice {1}.").format(
			get_money(payment.paid_amount), invoice
		),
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
		_("Referral added"),
		_("{0} signed up with your link. You get {1}% off once they start paying.").format(
			referral.referred_name or _("A friend"), frappe.utils.cint(percent)
		)
		if percent
		else _("{0} signed up with your link. We'll tell you when they start paying.").format(
			referral.referred_name or _("A friend")
		),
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
			_("Referral active"),
			_("{0} has started paying. Your referral discount is now {1}%.").format(
				referral.get("referred_name") or _("Your friend"),
				frappe.utils.cint(referrals.get_discount_percent(referrer)),
			),
			"/portal/account/refer",
			("Customer Referral", referral.get("name")),
		)


def send_visits_scheduled(subscription, names: list[str], is_first: bool) -> None:
	"""New visits of one subscription (Decision 10): the first visit at the start, then once when a month opens, so the
	rolling daily job does not write a row each week."""
	visits = frappe.get_all(
		VISIT, filters={"name": ["in", names]}, fields=["name", "scheduled_date"], order_by="scheduled_date"
	)
	if not visits:
		return
	if is_first:
		first = visits[0]
		body = _("Your visits are booked. Your first is {0}.")
		send_visits_booked(
			subscription, first, body.format(get_visit_date_text(getdate(first.scheduled_date)))
		)
		return
	for visit in visits:
		if not has_month_visit_before(subscription.name, visit):
			day = getdate(visit.scheduled_date)
			body = _("Your {0} visits are booked. Your first is {1}.").format(
				day.strftime("%B"), get_visit_date_text(day)
			)
			send_visits_booked(subscription, visit, body)


def has_month_visit_before(subscription: str, visit) -> bool:
	day = getdate(visit.scheduled_date)
	return bool(
		frappe.db.exists(
			VISIT,
			{
				"subscription": subscription,
				"scheduled_date": ["between", [day.replace(day=1), add_days(day, -1)]],
			},
		)
	)


def send_visits_booked(subscription, visit, body: str) -> None:
	notify(
		subscription.party,
		"Visit Scheduled",
		_("Visits booked"),
		body,
		f"/portal/schedule/{visit.name}",
		(VISIT, visit.name),
	)


def send_visit_skipped(visit) -> None:
	"""The customer skipped a visit: the confirmation."""
	notify(
		visit.customer,
		"Visit Skipped",
		_("Visit skipped"),
		_("We have skipped your {0} visit, as you asked. Your price does not change.").format(
			get_visit_date_text(getdate(visit.scheduled_date))
		),
		f"/portal/schedule/{visit.name}",
		(VISIT, visit.name),
	)


def send_visit_change_requested(visit) -> None:
	"""The customer asked to move a visit: the confirmation. A new request after a decline is a new row (Decision 8)."""
	notify(
		visit.customer,
		"Visit Change Requested",
		_("Move request received"),
		_("We have your request to move {0} to {1}. We will confirm or decline it in your portal.").format(
			get_visit_date_text(getdate(visit.scheduled_date)),
			get_visit_date_text(getdate(visit.requested_date)),
		),
		f"/portal/schedule/{visit.name}",
		(VISIT, visit.name),
		is_once=False,
	)


def send_visit_day_changed(customer: str, address, new_day: str, start_date) -> None:
	"""The property moved to a zone with another weekday (spec 034): until now an email only."""
	notify(
		customer,
		"Visit Day Changed",
		_("Visit day changed"),
		_("From {0} your visits at {2} are on {1}s.").format(
			get_visit_date_text(getdate(start_date)), new_day, get_property_text(address.name)
		),
		"/portal/schedule",
		("Address", address.name),
		is_once=False,
	)


def send_plan_started(subscription, method=None) -> None:
	"""Subscription after_insert: the customer's plan for a property."""
	if subscription.party_type != "Customer" or not subscription.get("custom_service_address"):
		return
	address = subscription.custom_service_address
	notify(
		subscription.party,
		"Plan Started",
		_("Plan started"),
		_("Your plan at {0} is active from {1}.").format(
			get_property_text(address), get_visit_date_text(getdate(subscription.start_date))
		),
		f"/portal/account/properties/{address}",
		("Subscription", subscription.name),
	)


def get_plan_rows(subscription) -> set:
	return {(row.plan, frappe.utils.cint(row.qty)) for row in subscription.get("plans") or []}


def send_plan_changed(subscription, method=None) -> None:
	"""Subscription on_update: its plan rows changed (a member offer, staff in Desk). One row per change."""
	before = subscription.get_doc_before_save()
	if (
		not before
		or subscription.flags.is_plan_change_told
		or subscription.party_type != "Customer"
		or get_plan_rows(before) == get_plan_rows(subscription)
	):
		return
	from portal.services.member_offer_plans import get_subscription_price

	address = subscription.get("custom_service_address")
	rows = [{"plan": row.plan, "qty": frappe.utils.cint(row.qty)} for row in subscription.plans]
	amount = get_subscription_price(rows, subscription)
	if amount is None:
		from portal.services import package_price

		package_price.log_missing(subscription.name, "The plan changed message was")
		return
	price = get_money(amount)
	notify(
		subscription.party,
		"Plan Changed",
		_("Plan changed"),
		_("Your plan at {0} is now {1} a month, from your next invoice.").format(
			get_property_text(address) if address else _("your property"), price
		),
		f"/portal/account/properties/{address}" if address else "/portal/account/properties",
		("Subscription", subscription.name),
		is_once=False,
	)


def send_billing_day_changed(customer: str, day: int, end_of_month: int) -> None:
	"""The customer picked a new billing day. One row per change (Decision 8)."""
	when = _("the last day") if day >= end_of_month else _("the {0}").format(get_ordinal(day))
	notify(
		customer,
		"Billing Day Changed",
		_("Billing day changed"),
		_("You will now be billed on {0} of each month.").format(when),
		"/portal/account/payments",
		("Customer", customer),
		is_once=False,
	)


def get_ordinal(day: int) -> str:
	suffix = "th" if 10 <= day % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
	return f"{day}{suffix}"
