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
	# Yesterday: a visit closed later than that is filing and tells the customer nothing (spec 072)
	done = make_visit(customer, add_days(getdate(), -1), crew)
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
		name="INV-DEMO-1048",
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
		"Visit moved",
		"We have moved your visit as you asked. Your new date is Thursday 10 December.",
		f"/portal/schedule/{visit}",
		("Service Visit", visit),
		is_once=False,
	)
	frappe.db.commit()
	return logs[0]


def seed_showcase() -> dict:
	"""Every kind of spec 049 on the same login, through the real events, for the docs screenshots and the hand check."""
	from unittest.mock import patch

	from portal.services import billing_events

	result = seed_notifications()
	customer = result["customer"]
	invoice = demo_invoice(customer)
	visit = frappe.get_all(
		"Service Visit", {"customer": customer}, pluck="name", order_by="scheduled_date desc"
	)[0]
	visit = frappe.get_doc("Service Visit", visit)
	invoice.due_date = add_days(getdate(), -3)
	with patch.object(billing_events, "get_invoice", return_value=frappe._dict(invoice)):
		billing_events.send_payment_failed(
			frappe._dict(
				name="E2E-PSLOG-1",
				status="Failed",
				linked_doctype="Sales Invoice",
				linked_docname=invoice.name,
				customer_authorization="E2E-CARD",
				amount=650,
			)
		)
		billing_events.send_invoice_overdue(
			frappe._dict(
				name="E2E-DUN-1",
				customer=customer,
				overdue_payments=[frappe._dict(sales_invoice=invoice.name)],
				dunning_fee=0,
				total_outstanding=650,
				posting_date=getdate(),
			)
		)
	with patch("portal.services.quote_link.get_share_key", return_value="demo"):
		billing_events.send_quote_sent(
			frappe._dict(name="E2E-QTN-1", quotation_to="Customer", party_name=customer)
		)
	notification_events.send_visit_skipped(visit)
	notification_events.send_billing_day_changed(customer, 25, 31)
	age_logs(
		{"Billing Day Changed": {"days": -4}, "Visit Skipped": {"days": -3}, "Invoice Overdue": {"hours": -5}}
	)
	frappe.db.commit()
	return {"customer": customer}
