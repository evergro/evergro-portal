"""Pay before the portal: an offer sign-up sees only the Finish screen until it pays (spec 064 Phase 1)."""

import frappe

from portal.api import portal as portal_api
from portal.services import sign_up_lock, visit_schedule
from portal.services.customer import get_customer_for_session
from portal.tests.test_offer_sign_up import EMAIL, SignUpCase


class TestSignUpLock(SignUpCase):
	def sign_up_and_log_in(self) -> str:
		customer = self.sign_up()["customer"]
		frappe.set_user(EMAIL)
		return customer

	def test_a_new_sign_up_is_locked_and_the_server_refuses_portal_calls(self):
		customer = self.sign_up_and_log_in()
		self.assertTrue(sign_up_lock.is_sign_up_unpaid(customer))
		with self.assertRaises(sign_up_lock.SignUpUnpaid):
			get_customer_for_session()
		with self.assertRaises(sign_up_lock.SignUpUnpaid):
			portal_api.get_home()

	def test_the_calls_that_pay_still_work_and_the_account_says_it_is_locked(self):
		customer = self.sign_up_and_log_in()
		self.assertEqual(get_customer_for_session(allow_unpaid=True), customer)
		self.assertTrue(portal_api.get_customers()[0]["isSignUpUnpaid"])
		finish = portal_api.get_finish_sign_up()
		self.assertTrue(finish["redirect"].startswith("/portal/account/payments/"))

	def test_a_saved_card_or_a_payment_unlocks_it(self):
		frappe.db.set_value("Item", "PKG-PREMIUM", "custom_target_hourly_rate", 200)
		customer = self.sign_up()["customer"]
		sign_up_lock.clear_on_payment(frappe._dict(party_type="Customer", party=customer))
		self.assertFalse(sign_up_lock.is_sign_up_unpaid(customer))
		sign_up_lock.mark_unpaid(customer)
		sign_up_lock.clear_on_payment(frappe._dict(customer=customer))
		self.assertFalse(sign_up_lock.is_sign_up_unpaid(customer))

	def test_a_customer_not_made_by_a_sign_up_is_never_locked(self):
		customer = self.sign_up()["customer"]
		frappe.db.set_value("Customer", customer, sign_up_lock.FLAG, 0)
		frappe.set_user(EMAIL)
		self.assertEqual(get_customer_for_session(), customer)
		self.assertFalse(portal_api.get_customers()[0]["isSignUpUnpaid"])


class TestNoVisitsBeforePayment(SignUpCase):
	def setUp(self):
		super().setUp()
		frappe.db.set_value("Item", "PKG-PREMIUM", "custom_target_hourly_rate", 200)

	def count_visits(self, subscription: str) -> int:
		return frappe.db.count("Service Visit", {"subscription": subscription})

	def test_an_unpaid_sign_up_has_no_visits_and_paying_makes_them(self):
		result = self.sign_up()
		self.assertEqual(self.count_visits(result["subscription"]), 0)
		sign_up_lock.clear_on_payment(frappe._dict(customer=result["customer"]))
		self.assertGreater(self.count_visits(result["subscription"]), 0)

	def test_the_daily_job_makes_none_while_unpaid(self):
		result = self.sign_up()
		visit_schedule.create_visits()
		self.assertEqual(self.count_visits(result["subscription"]), 0)
