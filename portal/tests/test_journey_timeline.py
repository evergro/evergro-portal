"""The "what happens next" card on Home (spec 061, Phase 7)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.api.portal import get_home
from portal.services import journey_timeline
from portal.tests.payment_utils import make_invoice, pay_invoice
from portal.tests.test_quote_follow_up import make_quotation
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_plan, make_service_item, make_subscription, make_visit

ITEM = "Journey Timeline Lawn"


def get_states(customer: str) -> dict:
	return {step["id"]: step["state"] for step in journey_timeline.get_timeline(customer)}


class TestTimeline(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		make_service_item(ITEM, target_rate=200)
		cls.plan = make_plan("Journey timeline weekly", ITEM, 800, 4)

	def setUp(self):
		self.email = f"journey-{frappe.generate_hash(length=6)}@example.com"
		self.customer = make_customer_with_login(self.email, f"Journey {self.email}")

	def tearDown(self):
		frappe.set_user("Administrator")

	def start_plan(self) -> None:
		subscription = make_subscription(self.customer, self.plan)
		frappe.db.set_value("Subscription", subscription, "status", "Active")

	def test_a_new_customer_waits_for_a_price(self):
		self.assertEqual(
			get_states(self.customer),
			{
				"enquiry": "done",
				"quote": "current",
				"signUp": "upcoming",
				"firstVisit": "upcoming",
				"firstInvoice": "upcoming",
			},
		)

	def test_an_open_quote_is_the_step_to_act_on_and_links_to_it(self):
		quote = make_quotation(self.customer, 1)
		step = next(step for step in journey_timeline.get_timeline(self.customer) if step["id"] == "quote")
		self.assertEqual((step["state"], step["link"]), ("current", f"/portal/quotes/{quote.name}"))

	def test_a_plan_moves_the_marker_to_the_first_visit_with_its_date(self):
		self.start_plan()
		address = make_address(self.customer, "9 Timeline Road")
		make_visit(self.customer, address, scheduled_date=add_days(nowdate(), 3), status="Upcoming")
		timeline = journey_timeline.get_timeline(self.customer)
		self.assertEqual(
			[step["state"] for step in timeline], ["done", "done", "done", "current", "upcoming"]
		)
		visit = timeline[3]
		self.assertEqual(visit["link"], "/portal/schedule")
		self.assertTrue(visit["detail"])

	def test_an_unpaid_first_invoice_is_current_and_a_paid_one_ends_the_journey(self):
		self.start_plan()
		address = make_address(self.customer, "10 Timeline Road")
		make_visit(self.customer, address, scheduled_date=add_days(nowdate(), -2), status="Completed")
		invoice = make_invoice(self.customer, 300, due_in=0)
		timeline = journey_timeline.get_timeline(self.customer)
		self.assertEqual(timeline[4]["state"], "current")
		self.assertEqual(timeline[4]["link"], "/portal/account/payments")
		pay_invoice(invoice)
		self.assertIsNone(journey_timeline.get_timeline(self.customer))

	def test_home_carries_only_the_session_customers_timeline(self):
		other = make_customer_with_login(f"other-{self.email}", "Journey Other")
		self.start_plan()
		frappe.set_user(f"other-{self.email}")
		states = {step["id"]: step["state"] for step in get_home()["timeline"]}
		self.assertEqual(states["signUp"], "upcoming")
		self.assertNotEqual(other, self.customer)
