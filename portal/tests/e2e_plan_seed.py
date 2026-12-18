"""Demo plan for the pause and cancel Playwright test. Never for production.

Run: bench --site evergro.local execute portal.tests.e2e_plan_seed.seed_plan
The login is plan-demo@example.com; its password comes from E2E_PLAN_PASSWORD. Running it again makes the plan afresh."""

import frappe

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
