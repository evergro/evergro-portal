import json

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api.portal import get_payment_method
from portal.services.payments import CARD_FIELDS
from portal.tests.payment_utils import SECRET_CODE, make_card
from portal.tests.utils import get_type_keys, make_customer_with_login


class TestPaymentMethod(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def login(self, email: str) -> str:
		customer = make_customer_with_login(email, f"Card {email}")
		return customer

	def test_no_card_returns_none(self):
		self.login("card-none@example.com")
		frappe.set_user("card-none@example.com")
		self.assertIsNone(get_payment_method())

	def test_one_card_has_the_payment_card_shape(self):
		customer = self.login("card-one@example.com")
		make_card(customer)
		frappe.set_user("card-one@example.com")
		card = get_payment_method()
		self.assertEqual(sorted(card), sorted(get_type_keys("PaymentCard")))
		self.assertEqual(card, {"type": "Visa", "last4": "4242", "expiry": "08/30", "cardholder": ""})

	def test_the_default_card_wins_over_a_newer_card(self):
		customer = self.login("card-default@example.com")
		make_card(customer, "1111", default=1)
		make_card(customer, "2222")
		frappe.set_user("card-default@example.com")
		self.assertEqual(get_payment_method()["last4"], "1111")

	def test_without_a_default_the_newest_card_wins(self):
		customer = self.login("card-newest@example.com")
		make_card(customer, "1111")
		newer = make_card(customer, "2222")
		frappe.db.set_value(
			"Paystack Customer Authorization", newer, "creation", frappe.utils.add_days(frappe.utils.now(), 1)
		)
		frappe.set_user("card-newest@example.com")
		self.assertEqual(get_payment_method()["last4"], "2222")

	def test_an_inactive_card_is_not_returned(self):
		customer = self.login("card-inactive@example.com")
		make_card(customer, active=0)
		frappe.set_user("card-inactive@example.com")
		self.assertIsNone(get_payment_method())

	def test_another_customers_card_is_never_returned(self):
		self.login("card-mine@example.com")
		theirs = self.login("card-theirs@example.com")
		make_card(theirs, "9999")
		frappe.set_user("card-mine@example.com")
		self.assertIsNone(get_payment_method())

	def test_an_unknown_brand_keeps_its_name(self):
		customer = self.login("card-verve@example.com")
		make_card(customer, brand="verve")
		frappe.set_user("card-verve@example.com")
		self.assertEqual(get_payment_method()["type"], "Verve")

	def test_the_authorization_code_never_leaves_the_server(self):
		customer = self.login("card-secret@example.com")
		make_card(customer)
		frappe.set_user("card-secret@example.com")
		self.assertNotIn(SECRET_CODE, json.dumps(get_payment_method()))
		self.assertNotIn("authorization_code", CARD_FIELDS)
