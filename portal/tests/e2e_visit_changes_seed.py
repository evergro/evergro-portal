"""Demo data for the skip and reschedule Playwright test (spec 042). Never for production.

Run: bench --site evergro.local execute portal.tests.e2e_visit_changes_seed.seed_visit_changes
The login is e2e-changes@example.com with the password in E2E_CUSTOMER_PASSWORD. Running it again starts afresh.
"""

import frappe
from frappe.utils import add_days, getdate

from portal.tests.e2e_seed import SERVICE, delete_visits, get_address, make_demo_customer, make_plan_and_crew

CUSTOMER = "E2E Changes Customer"
EMAIL = "e2e-changes@example.com"


def seed_visit_changes() -> dict:
	customer = make_demo_customer(CUSTOMER, EMAIL, "E2E_CUSTOMER_PASSWORD")
	names = frappe.get_all("Service Visit", {"customer": customer}, pluck="name")
	frappe.db.delete("ToDo", {"reference_type": "Service Visit", "reference_name": ["in", names or [""]]})
	frappe.db.delete("Notification Log", {"for_user": EMAIL})
	delete_visits([customer])
	make_plan_and_crew()
	skip, move = (make_upcoming(customer, days_ahead) for days_ahead in (5, 9))
	frappe.db.commit()
	return {"skip": skip, "move": move}


def make_upcoming(customer: str, days_ahead: int) -> str:
	day = add_days(getdate(), days_ahead)
	while day.weekday() > 4:
		day = add_days(day, 1)
	visit = frappe.get_doc(
		{
			"doctype": "Service Visit",
			"customer": customer,
			"address": get_address(customer),
			"service": SERVICE,
			"scheduled_date": day,
			"window_start": "09:00",
			"window_end": "11:00",
		}
	)
	return visit.insert(ignore_permissions=True).name
