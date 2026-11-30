"""Updating the card with a card check (spec 009, Phase 6): the R1 proves and saves the card, and comes off the next invoice."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt
from frappe_paystack.api import confirm_payment_attempt, validate_payment_link
from frappe_paystack.frappe_paystack.doctype.paystack_payment_log.paystack_payment_log import (
	create_payment_entry_from_log,
)

from portal.api.portal import get_payment_method, start_card_update
from portal.tests.payment_utils import VERIFY, FakePaystack, make_card, make_invoice
from portal.tests.utils import make_customer_with_login


def get_cash_ledger() -> str:
	company = frappe.defaults.get_global_default("company")
	return frappe.db.get_value(
		"Account", {"company": company, "account_type": "Cash", "is_group": 0}
	) or frappe.db.get_value("Account", {"company": company, "account_type": "Bank", "is_group": 0})


class CardUpdateTestCase(FrappeTestCase):
	"""Each test has its own customer, because booking the card check commits (as the webhook does)."""

	def setUp(self):
		self.email = f"card-update-{frappe.generate_hash(length=8)}@example.com"
		self.customer = make_customer_with_login(self.email, f"Card Update {self.email}")
		frappe.set_user(self.email)
		self.paystack = FakePaystack()
		verify = patch(VERIFY, side_effect=self.paystack.verify)
		verify.start()
		self.addCleanup(verify.stop)
		# A ledger to receive into, whatever the site's Paystack accounts are set to
		account = patch("frappe_paystack.utils.card_check.receiving_account", return_value=get_cash_ledger())
		account.start()
		self.addCleanup(account.stop)

	def tearDown(self):
		frappe.set_user("Administrator")

	def start(self) -> str:
		return start_card_update()["url"].rsplit("/", 1)[-1]

	def pay(self, log: str, last4: str = "1111") -> dict:
		"""Paystack's window took the card check, then the page asks the server to book it."""
		self.paystack.record(log, "success", 1, {"reference": log}, card_last4=last4)
		paid = confirm_payment_attempt(log)
		# The worker's job, queued for after the request commits, which a test never does
		create_payment_entry_from_log(log)
		return paid


class TestStartCardUpdate(CardUpdateTestCase):
	def test_it_opens_a_card_check_for_the_settings_amount(self):
		response = start_card_update()
		self.assertEqual(response["amount"], 1)
		log = frappe.get_doc("Paystack Payment Log", response["url"].rsplit("/", 1)[-1])
		self.assertEqual((log.linked_doctype, log.linked_docname, log.amount), ("Customer", self.customer, 1))
		self.assertEqual(log.save_card, 1)

	def test_the_amount_comes_from_the_settings(self):
		frappe.set_user("Administrator")
		settings = frappe.get_single("Evergro Portal Settings")
		settings.card_check_amount = 2
		settings.save()
		frappe.set_user(self.email)
		self.assertEqual(start_card_update()["amount"], 2)

	def test_a_second_tap_reuses_the_open_card_check(self):
		self.assertEqual(start_card_update(), start_card_update())

	def test_the_page_shows_a_card_check_and_no_saved_card(self):
		frappe.set_user("Administrator")
		make_card(self.customer, "4242")
		frappe.set_user(self.email)
		data = validate_payment_link(self.start())
		self.assertEqual(data["card_check"], 1)
		self.assertEqual(data["saved_cards"], [])
		self.assertTrue(data["is_payable"])
		self.assertEqual([line["name"] for line in data["lines"]], ["Card check"])
		# The checkout shows no line descriptions; its note "comes off your next invoice" is chosen by card_check
		self.assertEqual(data["lines"][0]["description"], "")


class TestCardCheckPaid(CardUpdateTestCase):
	def test_the_new_card_becomes_the_one_card(self):
		frappe.set_user("Administrator")
		old = make_card(self.customer, "4242", default=1)
		frappe.set_user(self.email)
		self.assertEqual(self.pay(self.start(), "1111"), {"paid": 1})
		self.assertEqual(get_payment_method()["last4"], "1111")
		self.assertEqual(
			frappe.db.get_value("Paystack Customer Authorization", old, ["active", "custom_default"]), (0, 0)
		)

	def test_the_charge_is_an_advance_that_comes_off_the_next_invoice(self):
		log = self.start()
		self.pay(log)
		frappe.set_user("Administrator")
		entry = frappe.db.get_value("Paystack Payment Log", log, "payment_entry")
		self.assertEqual(
			frappe.db.get_value("Payment Entry", entry, ["party", "unallocated_amount"]), (self.customer, 1)
		)
		invoice = make_invoice(self.customer, 800)
		self.assertEqual(flt(frappe.db.get_value("Sales Invoice", invoice, "outstanding_amount")), 799)

	def test_booking_twice_makes_one_advance(self):
		log = self.start()
		self.pay(log)
		self.assertEqual(confirm_payment_attempt(log), {"paid": 1})
		frappe.set_user("Administrator")
		self.assertEqual(frappe.db.count("Payment Entry", {"party": self.customer, "docstatus": 1}), 1)

	def test_a_declined_card_keeps_the_old_card(self):
		frappe.set_user("Administrator")
		make_card(self.customer, "4242", default=1)
		frappe.set_user(self.email)
		log = self.start()
		self.paystack.record(log, "failed", 1, {"reference": log}, card_last4="1111")
		self.assertEqual(confirm_payment_attempt(log), {"paid": 0})
		self.assertEqual(get_payment_method()["last4"], "4242")


class TestFailedBooking(CardUpdateTestCase):
	"""A booking that fails part-way leaves nothing booked, so the retry books it once."""

	def test_a_failed_booking_leaves_no_payment_entry_and_the_retry_books_once(self):
		log = self.start()
		group = frappe.db.get_value(
			"Account",
			{"company": frappe.defaults.get_global_default("company"), "is_group": 1, "root_type": "Asset"},
		)
		with patch("frappe_paystack.utils.card_check.receiving_account", return_value=group):
			self.pay(log)
		frappe.set_user("Administrator")
		self.assertIn("failed", frappe.db.get_value("Paystack Payment Log", log, "errors"))
		self.assertEqual(frappe.db.count("Payment Entry", {"party": self.customer, "docstatus": 1}), 0)

		create_payment_entry_from_log(log)
		self.assertEqual(frappe.db.count("Payment Entry", {"party": self.customer, "docstatus": 1}), 1)
		self.assertTrue(frappe.db.get_value("Paystack Payment Log", log, "payment_entry"))
