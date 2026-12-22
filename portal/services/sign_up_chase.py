"""The daily follow-up of an unpaid sign-up (spec 064 Phase 3): one reminder, then cancel. Off until switched on.

Nothing is deleted. A cancelled sign-up is a Customer still flagged unpaid, disabled, with the MARK comment."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, get_datetime, getdate, now_datetime
from frappe_paystack.utils.attempts import open_requests, retire_request
from frappe_paystack.utils.isolation import run_isolated

from portal.services import message_blocks, sign_up_blockers, sign_up_lock
from portal.services.customer_notifications import notify
from portal.services.serializers import get_visit_date_text

SETTINGS = "Evergro Portal Settings"
SWITCH = "chase_unpaid_sign_ups"
REMINDER_DAYS, CANCEL_DAYS = "sign_up_reminder_days", "sign_up_cancel_days"
KIND = "Sign-up Reminder"
FINISH_PATH = "/portal/finish-sign-up"
MARK = "Sign-up cancelled"
SAVEPOINT = "sign_up_chase"


def get_settings():
	# The stored values, so a site that has not migrated the fields yet reads as off
	values = frappe.db.get_singles_dict(SETTINGS)
	return frappe._dict(
		is_on=bool(cint(values.get(SWITCH))),
		reminder_days=cint(values.get(REMINDER_DAYS)),
		cancel_days=cint(values.get(CANCEL_DAYS)),
	)


def get_unpaid_customers(disabled: int = 0) -> list[str]:
	return frappe.get_all(
		"Customer",
		filters={sign_up_lock.FLAG: 1, "disabled": disabled},
		pluck="name",
		order_by="creation asc",
	)


def run_each(customers: list[str], action, prepare=None) -> None:
	"""Each customer saved whole or not at all, so one failure never stops the others.

	The commit right before the action starts a new transaction, so a `prepare` result is all it knows from before."""
	for customer in customers:
		try:
			prepared = [prepare(customer)] if prepare else []
			frappe.db.commit()  # nosemgrep - a scheduled job, not a document hook
			with run_isolated(SAVEPOINT):
				action(customer, *prepared)
			# Lets go of this customer's locks
			frappe.db.commit()  # nosemgrep - a scheduled job, not a document hook
		except Exception:
			frappe.log_error(title=f"Unpaid sign-up not handled: {customer}", message=frappe.get_traceback())


def chase_unpaid_sign_ups() -> None:
	"""Cron at 09:00, site time, so no reminder arrives in the night."""
	# Money that reached a cancelled sign-up is looked for even with the switch off
	run_each([name for name in get_unpaid_customers(disabled=1) if is_cancelled(name)], revive_if_paid)
	settings = get_settings()
	if settings.is_on:
		due = []
		run_each(get_unpaid_customers(), lambda customer: chase(customer, settings, due))
		# Apart, so the locks are the first thing read and the checks see what was there when they were taken
		run_each(due, cancel, prepare=get_lock_targets)


def is_due(subscription, days: int) -> bool:
	return bool(days) and now_datetime() >= add_days(get_datetime(subscription.creation), days)


def chase(customer: str, settings, due: list[str]) -> None:
	subscription = sign_up_blockers.get_sign_up_subscription(customer)
	if not subscription:
		# Staff changed the plans: nothing to remind about, and only a person may end it
		ask_staff_when_due(customer, settings)
		return
	if is_due(subscription, settings.cancel_days) and is_reminded_long_enough(subscription.name, settings):
		due.append(customer)
	elif is_due(subscription, settings.reminder_days):
		remind(customer, subscription, settings)


def ask_staff_when_due(customer: str, settings) -> None:
	plans = sign_up_blockers.get_subscriptions(customer)
	if plans and is_due(plans[-1], settings.cancel_days):
		make_todo(customer, get_staff_text(customer))


def is_reminded_long_enough(subscription: str, settings) -> bool:
	"""Nobody is cancelled without notice, also when the switch goes on over old sign-ups."""
	if not settings.reminder_days:
		return True
	sent = frappe.db.get_value(
		"Notification Log",
		{"type": KIND, "document_type": "Subscription", "document_name": subscription},
		"creation",
		order_by="creation asc",
	)
	notice = max(1, settings.cancel_days - settings.reminder_days)
	return bool(sent) and now_datetime() >= add_days(get_datetime(sent), notice)


def remind(customer: str, subscription, settings) -> None:
	"""Once for each sign-up: `notify` keeps one log a login and plan, and the email and WhatsApp ride on it."""
	if sign_up_blockers.has_money_record(customer) or sign_up_blockers.has_money_on_its_way(customer):
		return
	notify(
		customer,
		KIND,
		_("Finish your sign-up"),
		get_reminder_text(customer, subscription, settings),
		FINISH_PATH,
		("Subscription", subscription.name),
	)


def get_reminder_text(customer: str, subscription, settings) -> str:
	place = message_blocks.get_place_word(frappe.db.get_value("Customer", customer, "customer_group"))
	text = _("Your sign-up is not finished, so no visit to your {0} is booked yet.").format(place)
	if not settings.cancel_days:
		return f"{text} {_('Pay to book your first visit.')}"
	notice = max(1, settings.cancel_days - settings.reminder_days)
	last = max(
		getdate(add_days(get_datetime(subscription.creation), settings.cancel_days)),
		getdate(add_days(now_datetime(), notice)),
	)
	return f"{text} {_('Please pay by {0}, or we cancel the sign-up.').format(get_visit_date_text(last))}"


def get_lock_targets(customer: str) -> list[tuple[str, str]]:
	"""The Customer, its invoices and its Payment Logs: a payment attempt writes to its log, so it waits for us."""
	invoices = frappe.get_all("Sales Invoice", filters={"customer": customer}, pluck="name")
	logs = sign_up_blockers.get_payment_logs(customer)
	return [
		("Customer", customer),
		*[("Sales Invoice", name) for name in invoices],
		*[(sign_up_blockers.PAYMENT_LOG, log.name) for log in logs],
	]


def cancel(customer: str, targets: list[tuple[str, str]]) -> None:
	for doctype, name in targets:
		frappe.db.get_value(doctype, name, "name", for_update=True)
	blocker = sign_up_blockers.get_blocker(customer)
	if blocker == sign_up_blockers.STAFF:
		make_todo(customer, get_staff_text(customer))
	if blocker:
		return
	subscription = sign_up_blockers.get_sign_up_subscription(customer)
	orders = sign_up_blockers.get_sign_up_orders(customer, subscription)
	invoices = sign_up_blockers.get_own_invoices(customer)
	cancel_documents("Sales Invoice", invoices)
	cancel_documents("Sales Order", orders)
	close_links(customer)
	frappe.get_doc("Subscription", subscription.name).cancel_subscription(skip_all_visits=1)
	frappe.db.set_value("Customer", customer, "disabled", 1)
	add_mark(customer)


def cancel_documents(doctype: str, names: list[str]) -> None:
	# Stops frappe_paystack removing the dead logs at once; we delete nothing ourselves
	was_removing = frappe.flags.removing_unpaid_links
	frappe.flags.removing_unpaid_links = True
	try:
		for name in names:
			doc = frappe.get_doc(doctype, name)
			for request in open_requests(doc):
				retire_request(request.name)
			doc.reload()
			doc.flags.ignore_permissions = True
			doc.flags.ignore_links = True
			doc.cancel()
	finally:
		frappe.flags.removing_unpaid_links = was_removing


def close_links(customer: str) -> None:
	"""An expired link cannot be paid, so an old email cannot take money for a cancelled sign-up."""
	for log in sign_up_blockers.get_payment_logs(customer):
		frappe.db.set_value(
			sign_up_blockers.PAYMENT_LOG, log.name, "expires_at", now_datetime(), update_modified=False
		)


def add_mark(customer: str) -> None:
	frappe.get_doc(
		{
			"doctype": "Comment",
			"comment_type": "Info",
			"reference_doctype": "Customer",
			"reference_name": customer,
			"subject": MARK,
			"content": _("Sign-up cancelled because it was not paid."),
		}
	).insert(ignore_permissions=True)


def is_cancelled(customer: str) -> bool:
	"""By this job, and not since enabled. A customer staff disabled by hand is never one."""
	values = frappe.db.get_value("Customer", customer, ["disabled", sign_up_lock.FLAG], as_dict=True)
	if not values or not (values.disabled and values.get(sign_up_lock.FLAG)):
		return False
	mark = {"reference_doctype": "Customer", "reference_name": customer, "subject": MARK}
	return bool(frappe.db.exists("Comment", mark))


def get_staff_text(customer: str) -> str:
	return _(
		"The sign-up of {0} is not paid, but there is work on it, so it was not cancelled. Please check it."
	).format(customer)


def make_todo(customer: str, description: str) -> None:
	"""One open ToDo a customer, for the person who follows up quotes."""
	agent = frappe.db.get_single_value(SETTINGS, "quote_follow_up_agent")
	reference = {"reference_type": "Customer", "reference_name": customer, "status": "Open"}
	if frappe.db.exists("ToDo", reference):
		return
	if not agent:
		frappe.log_error(title=f"Unpaid sign-up needs staff: {customer}", message=description)
		return
	frappe.get_doc(
		{"doctype": "ToDo", "allocated_to": agent, "description": description, **reference}
	).insert(ignore_permissions=True)


def revive(customer: str) -> None:
	"""Money arrived after the cancel. ERPNext refuses a disabled customer, so enable it and tell staff."""
	frappe.db.set_value("Customer", customer, "disabled", 0)
	make_todo(
		customer,
		_("{0} paid after the sign-up was cancelled. Restart the plan, or refund the money.").format(
			customer
		),
	)


def revive_for_payment(payment, method=None) -> None:
	"""Payment Entry before_validate, ahead of ERPNext's disabled customer check."""
	if payment.payment_type == "Receive" and payment.party_type == "Customer" and is_cancelled(payment.party):
		revive(payment.party)


def revive_if_paid(customer: str) -> None:
	"""Money Paystack took that could not be booked: a Payment Log holds it."""
	logs = sign_up_blockers.get_payment_logs(customer)
	if any(sign_up_blockers.is_money_in_log(log) for log in logs):
		revive(customer)
