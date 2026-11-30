"""The customer's payment date and the limits on changing it (spec 016, Phases 2 and 3)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.api.portal import get_billing_day, update_billing_day
from portal.patches import set_no_billing_day_limit
from portal.services.billing_day import END_OF_MONTH
from portal.tests.payment_utils import make_card, make_invoice
from portal.tests.utils import get_type_keys, make_customer_with_login


class BillingDayTestCase(FrappeTestCase):
	def setUp(self):
		self.email = f"billing-{frappe.generate_hash(length=8)}@example.com"
		self.customer = make_customer_with_login(self.email, f"Billing {self.email}")

	def tearDown(self):
		frappe.set_user("Administrator")

	def set_interval(self, days):
		frappe.db.set_single_value("Evergro Portal Settings", "billing_day_change_interval_days", days)

	def set_day(self, day=None, changed_on=None):
		frappe.db.set_value(
			"Customer",
			self.customer,
			{"custom_billing_day": day, "custom_billing_day_changed_on": changed_on},
		)


class TestGetBillingDay(BillingDayTestCase):
	def test_shape_matches_the_type(self):
		frappe.set_user(self.email)
		self.assertEqual(sorted(get_billing_day()), sorted(get_type_keys("BillingDay")))

	def test_no_day_is_none(self):
		frappe.set_user(self.email)
		self.assertIsNone(get_billing_day()["day"])

	def test_the_day_set_in_desk_is_returned_as_a_number(self):
		self.set_day(25)
		make_card(self.customer)
		frappe.set_user(self.email)
		self.assertEqual(
			get_billing_day(), {"day": 25, "canChange": True, "reason": None, "nextChangeOn": None}
		)

	def test_another_customers_day_is_never_returned(self):
		other = make_customer_with_login(f"other-{self.email}", "Other Billing")
		frappe.db.set_value("Customer", other, "custom_billing_day", "10")
		self.set_day(25)
		frappe.set_user(self.email)
		self.assertEqual(get_billing_day()["day"], 25)


class TestLimits(BillingDayTestCase):
	def test_no_card_cannot_change(self):
		frappe.set_user(self.email)
		state = get_billing_day()
		self.assertFalse(state["canChange"])
		self.assertIn("card", state["reason"])

	def test_overdue_invoice_cannot_change(self):
		make_card(self.customer)
		make_invoice(self.customer, days_ago=10, due_in=3)
		frappe.set_user(self.email)
		state = get_billing_day()
		self.assertFalse(state["canChange"])
		self.assertIn("overdue invoice", state["reason"])

	def test_invoice_not_yet_due_can_change(self):
		make_card(self.customer)
		make_invoice(self.customer, days_ago=0, due_in=7)
		frappe.set_user(self.email)
		self.assertTrue(get_billing_day()["canChange"])

	def test_recent_change_says_when_it_is_allowed_again(self):
		self.set_interval(30)
		make_card(self.customer)
		self.set_day(25, changed_on=add_days(nowdate(), -10))
		frappe.set_user(self.email)
		state = get_billing_day()
		self.assertFalse(state["canChange"])
		self.assertEqual(state["nextChangeOn"], add_days(nowdate(), 20))

	def test_old_change_can_change_again(self):
		self.set_interval(30)
		make_card(self.customer)
		self.set_day(25, changed_on=add_days(nowdate(), -30))
		frappe.set_user(self.email)
		self.assertTrue(get_billing_day()["canChange"])


class TestUpdateBillingDay(BillingDayTestCase):
	def get_stored(self):
		return frappe.db.get_value(
			"Customer", self.customer, ["custom_billing_day", "custom_billing_day_changed_on"], as_dict=True
		)

	def test_a_customer_with_no_day_and_a_card_can_choose_one(self):
		make_card(self.customer)
		frappe.set_user(self.email)
		state = update_billing_day(day=12)
		self.assertEqual(state["day"], 12)
		self.assertEqual(str(self.get_stored().custom_billing_day_changed_on), nowdate())

	def test_days_outside_1_to_31_are_refused(self):
		make_card(self.customer)
		frappe.set_user(self.email)
		for day in (0, 32, -1):
			self.assertRaises(frappe.ValidationError, update_billing_day, day=day)
		self.assertFalse(self.get_stored().custom_billing_day)

	def test_the_29th_30th_and_31st_store_end_of_month(self):
		make_card(self.customer)
		frappe.set_user(self.email)
		for day in (29, 30, 31):
			frappe.db.set_value("Customer", self.customer, "custom_billing_day_changed_on", None)
			self.assertEqual(update_billing_day(day=day)["day"], END_OF_MONTH)
			self.assertEqual(self.get_stored().custom_billing_day, "31")

	def test_the_1st_stores_1(self):
		make_card(self.customer)
		frappe.set_user(self.email)
		self.assertEqual(update_billing_day(day=1)["day"], 1)

	def test_no_card_is_refused(self):
		frappe.set_user(self.email)
		self.assertRaises(frappe.ValidationError, update_billing_day, day=12)

	def test_overdue_invoice_is_refused(self):
		make_card(self.customer)
		make_invoice(self.customer, days_ago=10, due_in=3)
		frappe.set_user(self.email)
		self.assertRaises(frappe.ValidationError, update_billing_day, day=12)

	def test_no_interval_means_no_limit(self):
		self.set_interval(0)
		make_card(self.customer)
		frappe.set_user(self.email)
		update_billing_day(day=12)
		self.assertEqual(update_billing_day(day=13)["day"], 13)
		state = get_billing_day()
		self.assertTrue(state["canChange"])
		self.assertIsNone(state["reason"])

	def test_a_second_change_inside_the_interval_is_refused_with_the_date(self):
		self.set_interval(30)
		make_card(self.customer)
		frappe.set_user(self.email)
		update_billing_day(day=12)
		with self.assertRaises(frappe.ValidationError) as caught:
			update_billing_day(day=13)
		self.assertIn("You can change it again on", str(caught.exception))
		self.assertEqual(self.get_stored().custom_billing_day, "12")

	def test_a_desk_change_does_not_use_up_the_customers_change(self):
		make_card(self.customer)
		frappe.db.set_value("Customer", self.customer, "custom_billing_day", "10")
		frappe.set_user(self.email)
		self.assertIsNone(self.get_stored().custom_billing_day_changed_on)
		self.assertTrue(get_billing_day()["canChange"])

	def test_an_open_invoice_keeps_its_due_date(self):
		make_card(self.customer)
		invoice = make_invoice(self.customer, days_ago=0, due_in=7)
		due_date = frappe.db.get_value("Sales Invoice", invoice, "due_date")
		frappe.set_user(self.email)
		update_billing_day(day=20)
		self.assertEqual(frappe.db.get_value("Sales Invoice", invoice, "due_date"), due_date)

	def test_the_customer_comes_from_the_session(self):
		other = make_customer_with_login(f"other-{self.email}", "Other Billing")
		make_card(self.customer)
		frappe.set_user(self.email)
		update_billing_day(day=15)
		self.assertFalse(frappe.db.get_value("Customer", other, "custom_billing_day"))


class TestNoLimitPatch(FrappeTestCase):
	def run_patch_with(self, days):
		frappe.db.set_single_value("Evergro Portal Settings", "billing_day_change_interval_days", days)
		for _ in range(2):
			set_no_billing_day_limit.execute()
		return frappe.db.get_single_value("Evergro Portal Settings", "billing_day_change_interval_days")

	def test_the_old_default_becomes_no_limit(self):
		self.assertEqual(self.run_patch_with(30), 0)

	def test_a_value_the_owner_chose_stays(self):
		self.assertEqual(self.run_patch_with(14), 14)
