"""The winter rest told to customers (spec 061 Decision 26): a heads-up before it starts and a welcome back in its last
week. Each goes once to each customer with a running plan, for each closure.

Safe to run twice: `notify` writes one log for a login, kind and closure, so a second run, or a customer who joins
inside the window, sends nothing twice. The closure's row in the settings is the record the log points at."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate

from portal.services import customer_notifications, message_blocks, plan_access
from portal.services.properties import RUNNING_STATUSES

SETTINGS = "Evergro Portal Settings"
HEADS_UP = "Winter Rest Heads-up"
WELCOME_BACK = "Winter Rest Welcome Back"
LAST_WEEK_DAYS = 6
LINK = "/portal/schedule"


def get_closure_rows() -> list:
	return frappe.get_all(
		"Service Closure",
		filters={"parent": SETTINGS, "parenttype": SETTINGS},
		fields=["name", "from_date", "to_date"],
		order_by="from_date asc",
	)


def get_customers() -> list[str]:
	"""Customers whose plan is running and not ending."""
	return frappe.get_all(
		"Subscription",
		filters={
			"status": ["in", RUNNING_STATUSES],
			"party_type": "Customer",
			"cancel_at_period_end": 0,
		},
		pluck="party",
		distinct=True,
		order_by="party asc",
	)


def get_next_visit_date(customer: str, after):
	return frappe.db.get_value(
		"Service Visit",
		{"customer": customer, "status": "Upcoming", "scheduled_date": [">", getdate(after)]},
		"scheduled_date",
		order_by="scheduled_date asc",
	)


def send_closure_messages() -> None:
	"""Daily job. One customer's failure is logged and the others go on."""
	today = getdate()
	days = cint(plan_access.get_setting("closure_heads_up_days"))
	for row in get_closure_rows():
		if not (row.from_date and row.to_date):
			continue
		if add_days(row.from_date, -days) <= today < getdate(row.from_date):
			send_to_customers(row, HEADS_UP, send_heads_up)
		if add_days(row.to_date, -LAST_WEEK_DAYS) <= today <= getdate(row.to_date):
			send_to_customers(row, WELCOME_BACK, send_welcome_back)


def send_to_customers(row, kind: str, send) -> None:
	for customer in get_customers():
		frappe.db.savepoint("closure_message")
		try:
			send(customer, row)
		except Exception:
			frappe.db.rollback(save_point="closure_message")
			frappe.log_error(title=f"{kind} not sent to {customer}")


def get_range_text(row) -> str:
	return _("{0} to {1}").format(
		plan_access.get_date_text(row.from_date), plan_access.get_date_text(row.to_date)
	)


def send_heads_up(customer: str, row) -> None:
	customer_notifications.notify(
		customer,
		HEADS_UP,
		_("Your lawn gets a winter rest"),
		_(
			"We take a short winter break from {0}, when grass barely grows. You pay the same each month, all year. Your visits start again after the break."
		).format(get_range_text(row)),
		LINK,
		(SETTINGS, row.name),
		whatsapp_values={
			"from_date": plan_access.get_date_text(row.from_date),
			"to_date": plan_access.get_date_text(row.to_date),
			"link": message_blocks.get_portal_link(LINK),
		},
	)


def send_welcome_back(customer: str, row) -> None:
	"""Only when a visit is booked after the break: the message names its date."""
	next_visit = get_next_visit_date(customer, row.to_date)
	if not next_visit:
		return
	date_text = plan_access.get_date_text(next_visit)
	customer_notifications.notify(
		customer,
		WELCOME_BACK,
		_("We are back after the winter rest"),
		_("Our winter break ends on {0}. Your next visit is {1}.").format(
			plan_access.get_date_text(row.to_date), date_text
		),
		LINK,
		(SETTINGS, row.name),
		whatsapp_values={
			"to_date": plan_access.get_date_text(row.to_date),
			"visit_date": date_text,
			"link": message_blocks.get_portal_link(LINK),
		},
	)
