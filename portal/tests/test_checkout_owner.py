"""The frappe_paystack checkout page for a logged-in portal customer (spec 009, phases 4 and 5).

They live here, not in frappe_paystack, because they need the portal's customer link and the site's gateway,
and frappe_paystack's own suite needs ERPNext's _Test Company fixtures, which evergro.local does not have."""

import json
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe_paystack.api import (
	pay_with_saved_card,
	start_payment_attempt,
	update_payer_details,
	validate_payment_link,
)
from frappe_paystack.utils.attempts import PaymentInProgress
from frappe_paystack.utils.payer_details import InvalidPayerDetails

from portal.api.portal import start_invoice_payment
from portal.tests.payment_utils import (
	SECRET_CODE,
	VERIFY,
	FakePaystack,
	get_customer,
	make_card,
	make_invoice,
	pay_invoice,
)
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address

OWNER = "owner-checkout@example.com"
OTHER = "owner-checkout-other@example.com"
CHARGE = "frappe_paystack.api.charge_authorization"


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
	def setUp(self):
		self.paystack = FakePaystack()

	def pay(self, reference: str, card: str | None = None, result: dict | None = None):
		if result:
			self.paystack.outcome = result["status"]
		with (
			patch(CHARGE, side_effect=self.paystack.charge) as charge,
			patch(VERIFY, side_effect=self.paystack.verify),
		):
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

	def test_a_double_tap_charges_once_and_settles_the_payment(self):
		reference = self.open_checkout()
		first = self.pay(reference)
		second = self.pay(reference)
		first.assert_called_once()
		second.assert_not_called()
		# The second tap found the first charge paid at Paystack and booked it, as the webhook would
		invoice = frappe.db.get_value("Paystack Payment Log", reference, "linked_docname")
		self.assertEqual(frappe.db.get_value("Sales Invoice", invoice, "outstanding_amount"), 0)

	def test_the_saved_card_works_after_the_paystack_window_was_cancelled(self):
		reference = self.open_checkout()
		# The popup sent the log name to Paystack, and the customer closed it
		self.paystack.record(reference, "abandoned", 600, {"reference": reference})
		charge = self.pay(reference)
		self.assertEqual(charge.call_args.kwargs["reference"], f"{reference}-2")
		self.assertEqual(charge.call_args.kwargs["metadata"]["reference"], reference)

	def test_a_card_can_be_tried_again_after_a_decline(self):
		reference = self.open_checkout()
		with self.assertRaisesRegex(frappe.ValidationError, "declined"):
			self.pay(reference, result={"status": "failed"})
		self.paystack.outcome = "success"
		charge = self.pay(reference)
		self.assertEqual(charge.call_args.kwargs["reference"], f"{reference}-2")

	def test_a_payment_still_in_progress_is_not_charged_again(self):
		reference = self.open_checkout()
		self.paystack.record(reference, "ongoing", 600, {"reference": reference})
		with (
			patch(CHARGE, side_effect=self.paystack.charge) as charge,
			patch(VERIFY, side_effect=self.paystack.verify),
			self.assertRaises(PaymentInProgress),
		):
			pay_with_saved_card(reference, self.card)
		charge.assert_not_called()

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
			self.pay(reference, result={"status": "failed"})


class TestUpdatePayerDetails(FrappeTestCase):
	"""Each test has its own customer, because saving details changes the customer's records."""

	def setUp(self):
		self.email = f"details-{frappe.generate_hash(length=8)}@example.com"
		self.customer = make_customer_with_login(self.email, f"Details {self.email}")
		self.address = make_address(self.customer, "1 Old Road")
		frappe.set_user("Administrator")
		invoice = make_invoice(self.customer, 500)
		frappe.set_user(self.email)
		self.reference = start_invoice_payment(invoice)["url"].rsplit("/", 1)[-1]

	def tearDown(self):
		frappe.set_user("Administrator")

	def save(self, **overrides):
		values = {
			"email": "billing@example.com",
			"mobile": "0831234567",
			"address_line1": "2 New Street",
			"city": "Johannesburg",
			"pincode": "2193",
			**overrides,
		}
		return update_payer_details(self.reference, **values)

	def test_the_owner_saves_email_mobile_and_billing_address(self):
		saved = self.save()
		self.assertEqual(saved["email"], "billing@example.com")
		self.assertEqual(saved["mobile"], "0831234567")
		self.assertEqual(saved["billing_address"], "2 New Street, Johannesburg, 2193")
		self.assertEqual(
			frappe.db.get_value("Customer", self.customer, ["email_id", "mobile_no"]),
			("billing@example.com", "0831234567"),
		)
		contact = frappe.get_doc(
			"Contact", frappe.db.get_value("Customer", self.customer, "customer_primary_contact")
		)
		self.assertEqual((contact.email_id, contact.mobile_no), ("billing@example.com", "0831234567"))
		# The billing address is changed in place, not added to
		self.assertEqual(frappe.db.get_value("Address", self.address, "address_line1"), "2 New Street")

	def test_saving_twice_keeps_one_primary_email(self):
		self.save()
		self.save(email="second@example.com")
		contact = frappe.get_doc(
			"Contact", frappe.db.get_value("Customer", self.customer, "customer_primary_contact")
		)
		self.assertEqual(
			[row.email_id for row in contact.email_ids if row.is_primary], ["second@example.com"]
		)

	def test_an_address_that_is_also_the_service_address_never_moves(self):
		frappe.db.set_value("Address", self.address, "is_shipping_address", 1)
		self.save()
		self.assertEqual(frappe.db.get_value("Address", self.address, "address_line1"), "1 Old Road")
		self.assertEqual(self.save()["billing_address"], "2 New Street, Johannesburg, 2193")

	def test_a_bad_email_or_an_empty_address_is_refused(self):
		with self.assertRaises(InvalidPayerDetails):
			self.save(email="not-an-email")
		with self.assertRaises(InvalidPayerDetails):
			self.save(address_line1=" ", city="")

	def test_a_guest_and_another_customers_user_are_refused(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			self.save()
		frappe.set_user(OTHER)
		with self.assertRaises(frappe.PermissionError):
			self.save()
		self.assertEqual(frappe.db.get_value("Address", self.address, "address_line1"), "1 Old Road")


class TestCheckoutAssetVersion(FrappeTestCase):
	"""Browsers cache assets for hours: a changed checkout script must get a new URL, or the old one runs."""

	def test_the_script_url_changes_when_the_script_changes(self):
		import os

		checkout_page = frappe.get_module("frappe_paystack.www.paystack-checkout.index")
		path = frappe.get_app_path("frappe_paystack", "public", "js", "paystack_checkout.js")
		before = os.stat(path)
		try:
			os.utime(path, (before.st_atime, before.st_mtime - 3600))
			older = checkout_page.get_context(frappe._dict()).script_version
			os.utime(path, (before.st_atime, before.st_mtime))
			newer = checkout_page.get_context(frappe._dict()).script_version
		finally:
			os.utime(path, (before.st_atime, before.st_mtime))
		self.assertNotEqual(older, newer)


class TestStartPaymentAttempt(CheckoutOwnerTestCase):
	"""The Paystack window: a guest can pay a link too, so this needs no login."""

	def attempt(self, reference: str, paystack: FakePaystack) -> dict:
		frappe.set_user("Guest")
		with patch(VERIFY, side_effect=paystack.verify):
			return start_payment_attempt(reference)

	def test_the_first_window_uses_the_log_name(self):
		reference = self.open_checkout()
		self.assertEqual(self.attempt(reference, FakePaystack()), {"reference": reference})

	def test_each_window_after_a_closed_one_gets_the_next_reference(self):
		reference = self.open_checkout()
		paystack = FakePaystack()
		paystack.record(reference, "abandoned", 600, {"reference": reference})
		self.assertEqual(self.attempt(reference, paystack), {"reference": f"{reference}-2"})
		paystack.record(f"{reference}-2", "failed", 600, {"reference": reference})
		self.assertEqual(self.attempt(reference, paystack), {"reference": f"{reference}-3"})

	def test_a_link_paystack_already_took_is_settled_not_charged(self):
		reference = self.open_checkout(rate=450)
		paystack = FakePaystack()
		paystack.record(reference, "success", 450, {"reference": reference})
		self.assertEqual(self.attempt(reference, paystack), {"paid": 1})
		frappe.set_user("Administrator")
		self.assertIn(
			frappe.db.get_value("Paystack Payment Log", reference, "status"), ("Processed", "Completed")
		)
		invoice = frappe.db.get_value("Paystack Payment Log", reference, "linked_docname")
		self.assertEqual(frappe.db.get_value("Sales Invoice", invoice, "outstanding_amount"), 0)


class TestPaystackTransactionLookup(FrappeTestCase):
	"""Paystack's verify answers 400 "Transaction reference not found" for a reference it was never sent."""

	def lookup(self, status: int, message: str):
		import requests
		from frappe_paystack.utils.attempts import paystack_transaction

		response = requests.Response()
		response.status_code = status
		response._content = json.dumps({"status": False, "message": message}).encode()
		error = requests.HTTPError(response=response)
		with patch(
			"frappe_paystack.utils.reconciliation.ReconciliationEngine.verify_reference", side_effect=error
		):
			return paystack_transaction(frappe.defaults.get_global_default("company"), "never-sent")

	def test_a_reference_paystack_never_saw_is_none(self):
		self.assertIsNone(self.lookup(400, "Transaction reference not found"))

	def test_any_other_refusal_still_raises(self):
		import requests

		with self.assertRaises(requests.HTTPError):
			self.lookup(400, "Invalid key")
