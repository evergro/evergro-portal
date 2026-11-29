"""The frappe_paystack checkout page for a logged-in portal customer (spec 009, phases 4 and 5).

They live here, not in frappe_paystack, because they need the portal's customer link and the site's gateway,
and frappe_paystack's own suite needs ERPNext's _Test Company fixtures, which evergro.local does not have."""

import json
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe_paystack.api import pay_with_saved_card, validate_payment_link

from portal.api.portal import start_invoice_payment
from portal.tests.payment_utils import SECRET_CODE, make_card, make_invoice, pay_invoice
from portal.tests.utils import make_customer_with_login

OWNER = "owner-checkout@example.com"
OTHER = "owner-checkout-other@example.com"
CHARGE = "frappe_paystack.api.charge_authorization"


def get_customer(email: str, customer_name: str) -> str:
	# A declined charge commits (frappe_paystack keeps the failure), so a customer can outlive a test run
	return frappe.db.exists("Customer", customer_name) or make_customer_with_login(email, customer_name)


def get_card(customer: str, last4: str) -> str:
	return frappe.db.get_value(
		"Paystack Customer Authorization", {"customer": customer, "last4": last4}
	) or make_card(customer, last4)


class CheckoutOwnerTestCase(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = get_customer(OWNER, "Owner Checkout")
		cls.other = get_customer(OTHER, "Owner Checkout Other")
		cls.card = get_card(cls.customer, "4242")
		cls.other_card = get_card(cls.other, "9999")

	def tearDown(self):
		frappe.set_user("Administrator")

	def open_checkout(self, rate: float = 600) -> str:
		"""A new invoice for the owner and its checkout reference, as the owner opens it in the portal."""
		frappe.set_user("Administrator")
		invoice = make_invoice(self.customer, rate)
		frappe.set_user(OWNER)
		return start_invoice_payment(invoice)["url"].rsplit("/", 1)[-1]


class TestCheckoutPageData(CheckoutOwnerTestCase):
	def test_the_owner_sees_their_saved_card_and_login_email(self):
		reference = self.open_checkout()
		data = validate_payment_link(reference)
		self.assertEqual(data["is_owner"], 1)
		self.assertEqual(data["owner_email"], OWNER)
		self.assertEqual(
			data["saved_cards"], [{"name": self.card, "brand": "Visa", "last4": "4242", "expiry": "08/30"}]
		)

	def test_a_guest_with_the_link_sees_no_card(self):
		reference = self.open_checkout()
		frappe.set_user("Guest")
		data = validate_payment_link(reference)
		self.assertEqual((data["is_owner"], data["saved_cards"]), (0, []))
		self.assertNotIn("owner_email", data)

	def test_another_customers_user_sees_no_card(self):
		reference = self.open_checkout()
		frappe.set_user(OTHER)
		self.assertEqual(validate_payment_link(reference)["saved_cards"], [])

	def test_the_page_data_never_holds_the_authorization_code(self):
		reference = self.open_checkout()
		self.assertNotIn(SECRET_CODE, json.dumps(validate_payment_link(reference), default=str))


class TestPayWithSavedCard(CheckoutOwnerTestCase):
	def pay(self, reference: str, card: str | None = None, result: dict | None = None):
		with patch(CHARGE, return_value=result or {"status": "success"}) as charge:
			pay_with_saved_card(reference, card or self.card)
		return charge

	def test_the_owner_pays_with_their_saved_card(self):
		reference = self.open_checkout(rate=650)
		charge = self.pay(reference)
		charge.assert_called_once()
		self.assertEqual(charge.call_args.kwargs["amount"], 650)
		self.assertEqual(charge.call_args.kwargs["reference"], reference)
		self.assertEqual(charge.call_args.kwargs["authorization_code"], SECRET_CODE)
		# Neither the card nor the customer has an email, so Paystack gets the login's
		self.assertEqual(charge.call_args.kwargs["email"], OWNER)
		self.assertEqual(
			frappe.db.get_value("Paystack Payment Log", reference, "customer_authorization"), self.card
		)

	def test_a_double_tap_charges_once(self):
		reference = self.open_checkout()
		charge = self.pay(reference)
		with self.assertRaisesRegex(frappe.ValidationError, "already charged"):
			self.pay(reference)
		charge.assert_called_once()

	def test_a_guest_is_refused(self):
		reference = self.open_checkout()
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			self.pay(reference)

	def test_another_customers_user_cannot_charge_the_owners_card(self):
		reference = self.open_checkout()
		frappe.set_user(OTHER)
		with self.assertRaises(frappe.PermissionError):
			self.pay(reference, self.card)

	def test_another_customers_card_is_refused(self):
		reference = self.open_checkout()
		with self.assertRaises(frappe.PermissionError):
			self.pay(reference, self.other_card)

	def test_a_paid_invoice_is_refused(self):
		reference = self.open_checkout()
		frappe.set_user("Administrator")
		pay_invoice(frappe.db.get_value("Paystack Payment Log", reference, "linked_docname"))
		frappe.set_user(OWNER)
		with self.assertRaisesRegex(frappe.ValidationError, "can no longer be paid"):
			self.pay(reference)

	def test_a_declined_card_says_so(self):
		reference = self.open_checkout()
		with self.assertRaisesRegex(frappe.ValidationError, "declined: Insufficient funds"):
			self.pay(reference, result={"status": "failed", "gateway_response": "Insufficient funds"})
