"""Demo plan for the pause and cancel Playwright test. Never for production.

Run: bench --site evergro.local execute portal.tests.e2e_plan_seed.seed_plan
The login is plan-demo@example.com; its password comes from E2E_PLAN_PASSWORD. Running it again makes the plan afresh."""

import frappe
from frappe.utils import add_days, getdate

from portal.tests.e2e_seed import prepare_demo_login
from portal.tests.plan_utils import make_running_plan

EMAIL = "plan-demo@example.com"
SETTINGS = "Evergro Portal Settings"


def seed_plan() -> str:
	frappe.set_user("Administrator")
	frappe.db.set_single_value(SETTINGS, "service_visit_weeks_ahead", 6)
	frappe.db.set_single_value(SETTINGS, "pause_maximum_share_percent", 100)
	_customer, _address, name = make_running_plan(EMAIL, "9 Plan Demo Road")
	# Pauses and a waiting change from an earlier run are gone with the old Subscription
	prepare_demo_login(EMAIL, "E2E_PLAN_PASSWORD")
	frappe.db.commit()
	return name


def seed_winter_rest() -> str:
	"""The demo plan with a winter rest starting in three days and one completed visit this year, for the Schedule band
	and the Home line. `clear_winter_rest` removes the rest again."""
	from portal.tests.plan_utils import set_closure
	from portal.tests.visit_utils import make_visit

	name = seed_plan()
	customer, address = frappe.db.get_value("Subscription", name, ["party", "custom_service_address"])
	set_closure(add_days(getdate(), 3), add_days(getdate(), 16))
	make_visit(customer, address, scheduled_date=getdate().replace(month=1, day=2), status="Completed")
	frappe.db.commit()
	return name


def clear_winter_rest() -> None:
	frappe.db.delete("Service Closure", {"parent": SETTINGS})
	frappe.db.commit()
