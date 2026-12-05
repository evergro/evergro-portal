"""Demo notifications for the bell's Playwright test and the docs screenshots (spec 044). Never for production.

Run: bench --site evergro.local execute portal.tests.e2e_notifications_seed.seed_notifications
The login is e2e-notifications@example.com with the password in E2E_CUSTOMER_PASSWORD. Running it again starts afresh.
Each row is made by the real event, so the list shows the real wording; the push is never sent (no subscription).
"""

import frappe
from frappe.utils import add_days, add_to_date, getdate, now_datetime

from portal.services import notification_events
from portal.tests.e2e_seed import SERVICE, delete_visits, get_address, make_demo_customer, make_plan_and_crew

CUSTOMER = "E2E Notifications Customer"
EMAIL = "e2e-notifications@example.com"


def seed_notifications() -> dict:
	customer = make_demo_customer(CUSTOMER, EMAIL, "E2E_CUSTOMER_PASSWORD")
	frappe.db.delete("Notification Log", {"for_user": EMAIL})
	frappe.db.delete("Customer Referral", {"referrer": customer})
	delete_visits([customer])
	_plan, crew = make_plan_and_crew()
	tomorrow = make_visit(customer, add_days(getdate(), 1), crew)
	notification_events.send_visit_reminder(tomorrow)
	done = make_visit(customer, add_days(getdate(), -2), crew)
	done.update({"status": "Completed", "arrival_time": "08:05", "finish_time": "09:40"})
	done.save(ignore_permissions=True)
	notification_events.send_invoice_issued(demo_invoice(customer))
	frappe.get_doc(
		{"doctype": "Customer Referral", "referrer": customer, "referred_name": "Thandi Mokoena"}
	).insert(ignore_permissions=True)
	age_logs({"Visit Done": {"days": -2}, "Invoice Issued": {"days": -9}, "Referral Added": {"hours": -3}})
	frappe.db.set_value("Notification Log", {"for_user": EMAIL, "type": "Invoice Issued"}, "read", 1)
	frappe.db.commit()
	return {
		"customer": customer,
		"logs": frappe.get_all("Notification Log", {"for_user": EMAIL}, pluck="name"),
	}


def make_visit(customer: str, day, crew: list[str]):
	return frappe.get_doc(
		{
			"doctype": "Service Visit",
			"customer": customer,
			"address": get_address(customer),
			"service": SERVICE,
			"scheduled_date": day,
			"window_start": "08:00",
			"window_end": "10:00",
			"crew": [{"employee": employee} for employee in crew],
		}
	).insert(ignore_permissions=True)


def demo_invoice(customer: str):
	"""Only what the event reads: the demo needs the message, not an invoice in the books."""
	first = getdate().replace(day=1)
	return frappe._dict(
		name=f"E2E-NOTIFY-{customer}",
		customer=customer,
		is_return=0,
		posting_date=first,
		due_date=add_days(first, 7),
		grand_total=1250,
	)


def age_logs(ages: dict) -> None:
	for kind, delta in ages.items():
		for name in frappe.get_all("Notification Log", {"for_user": EMAIL, "type": kind}, pluck="name"):
			frappe.db.set_value(
				"Notification Log",
				name,
				"creation",
				add_to_date(now_datetime(), **delta),
				update_modified=False,
			)


def send_new_notification() -> str:
	"""A row that arrives while the portal is open, for the desktop toast (spec 049): a reschedule answer, which may come
	more than once for one visit."""
	from portal.services.customer_notifications import notify

	customer = frappe.db.get_value("Customer", {"customer_name": CUSTOMER}, "name")
	visit = frappe.get_all(
		"Service Visit", {"customer": customer}, pluck="name", order_by="scheduled_date desc"
	)[0]
	logs = notify(
		customer,
		"Visit Moved",
		"Visit moved to Thursday",
		"Your reschedule request was accepted. New date: Thursday, 09:00 to 11:00.",
		f"/portal/schedule/{visit}",
		("Service Visit", visit),
		is_once=False,
	)
	frappe.db.commit()
	return logs[0]
