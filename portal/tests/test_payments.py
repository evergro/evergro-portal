import json
from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api.portal import download_invoice, get_payment_method, get_transactions, start_invoice_payment
from portal.services.payments import CARD_FIELDS, InvoiceAlreadyPaid
from portal.tests.payment_utils import (
	SECRET_CODE,
	VERIFY,
	FakePaystack,
	get_customer,
	make_card,
	make_invoice,
	pay_invoice,
)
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
		default = make_card(customer, "1111", default=1)
		newer = make_card(customer, "2222")
		# Legacy data from before one card per customer: both active. Saving a card now switches the others off
		frappe.db.set_value("Paystack Customer Authorization", default, {"active": 1, "custom_default": 1})
		frappe.db.set_value("Paystack Customer Authorization", newer, "custom_default", 0)
		frappe.set_user("card-default@example.com")
		self.assertEqual(get_payment_method()["last4"], "1111")

	def test_without_a_default_the_newest_card_wins(self):
		customer = self.login("card-newest@example.com")
		older = make_card(customer, "1111")
		newer = make_card(customer, "2222")
		# Legacy data: two active cards and no default
		frappe.db.set_value(
			"Paystack Customer Authorization",
			{"name": ["in", [older, newer]]},
			{"active": 1, "custom_default": 0},
		)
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


class TestTransactions(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = make_customer_with_login("history-mine@example.com", "History Mine")
		cls.other = make_customer_with_login("history-theirs@example.com", "History Theirs")
		cls.paid = make_invoice(cls.customer, 800, days_ago=40)
		cls.payment = pay_invoice(cls.paid)
		cls.overdue = make_invoice(cls.customer, 600, days_ago=20)
		cls.due = make_invoice(cls.customer, 500, days_ago=1)
		cls.cancelled = make_invoice(cls.customer, 300, days_ago=2)
		frappe.get_doc("Sales Invoice", cls.cancelled).cancel()
		cls.draft = make_invoice(cls.customer, 200, submit=False)
		cls.theirs = make_invoice(cls.other, 900)

	def setUp(self):
		frappe.set_user("history-mine@example.com")

	def tearDown(self):
		frappe.set_user("Administrator")

	def by_id(self) -> dict:
		return {row["id"]: row for row in get_transactions()}

	def test_each_row_has_the_keys_of_the_transaction_type(self):
		for row in get_transactions():
			self.assertEqual(sorted(row), sorted(get_type_keys("Transaction")))

	def test_invoice_status_follows_outstanding_and_due_date(self):
		rows = self.by_id()
		self.assertEqual(rows[self.paid]["status"], "Paid")
		self.assertEqual(rows[self.overdue]["status"], "Overdue")
		self.assertEqual(rows[self.due]["status"], "Due")
		self.assertEqual(rows[self.due]["amount"], 500)

	def test_an_invoice_shows_the_rounded_total_the_customer_pays(self):
		frappe.db.set_single_value("Global Defaults", "disable_rounded_total", 0)
		frappe.set_user("Administrator")
		rounded = make_invoice(self.customer, 650.4, days_ago=3)
		frappe.set_user("history-mine@example.com")
		invoice = frappe.get_doc("Sales Invoice", rounded)
		self.assertEqual((invoice.grand_total, invoice.rounded_total), (650.4, 650))
		self.assertEqual(self.by_id()[rounded]["amount"], 650)

	def test_a_payment_entry_is_a_paid_payment(self):
		row = self.by_id()[self.payment]
		self.assertEqual((row["type"], row["status"], row["amount"]), ("Payment", "Paid", 800))

	def test_cancelled_draft_and_other_customers_invoices_are_left_out(self):
		rows = self.by_id()
		for name in (self.cancelled, self.draft, self.theirs):
			self.assertNotIn(name, rows)

	def test_newest_first(self):
		ids = [row["id"] for row in get_transactions()]
		self.assertLess(ids.index(self.due), ids.index(self.overdue))
		self.assertLess(ids.index(self.overdue), ids.index(self.paid))

	def test_download_returns_the_invoice_pdf(self):
		# wkhtmltopdf fetches the print styles from the site's own address, which this machine cannot resolve for a
		# `*.local` site, so the page it loads is the local web server
		with patch.dict(frappe.local.conf, {"host_name": "http://127.0.0.1:8000"}):
			download_invoice(self.due)
		self.assertEqual(frappe.local.response.type, "pdf")
		self.assertEqual(frappe.local.response.filename, f"{self.due}.pdf")
		self.assertTrue(frappe.local.response.filecontent.startswith(b"%PDF"))

	def test_download_refuses_another_customers_invoice_and_a_draft(self):
		for name in (self.theirs, self.draft, self.cancelled):
			with self.assertRaises(frappe.DoesNotExistError):
				download_invoice(name)


class TestStartInvoicePayment(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = get_customer("checkout-mine@example.com", "Checkout Mine")
		cls.other = get_customer("checkout-theirs@example.com", "Checkout Theirs")

	def setUp(self):
		self.paystack = FakePaystack()
		verify = patch(VERIFY, side_effect=self.paystack.verify)
		verify.start()
		self.addCleanup(verify.stop)
		frappe.set_user("checkout-mine@example.com")

	def tearDown(self):
		frappe.set_user("Administrator")

	def make_invoice(self, customer=None, **values):
		frappe.set_user("Administrator")
		invoice = make_invoice(customer or self.customer, **values)
		frappe.set_user("checkout-mine@example.com")
		return invoice

	def test_it_returns_the_checkout_page_for_the_outstanding_amount(self):
		invoice = self.make_invoice(rate=750)
		url = start_invoice_payment(invoice)["url"]
		self.assertRegex(url, r"^/paystack-checkout/[\w-]+$")
		log = frappe.get_doc("Paystack Payment Log", url.rsplit("/", 1)[-1])
		self.assertEqual(
			(log.linked_doctype, log.linked_docname, log.amount), ("Sales Invoice", invoice, 750)
		)

	def test_a_second_call_reuses_the_open_checkout(self):
		invoice = self.make_invoice()
		self.assertEqual(start_invoice_payment(invoice), start_invoice_payment(invoice))
		self.assertEqual(frappe.db.count("Payment Request", {"reference_name": invoice, "docstatus": 1}), 1)

	def test_another_customers_invoice_is_refused(self):
		invoice = self.make_invoice(self.other)
		with self.assertRaises(frappe.DoesNotExistError):
			start_invoice_payment(invoice)

	def test_a_paid_invoice_is_refused(self):
		invoice = self.make_invoice()
		frappe.set_user("Administrator")
		pay_invoice(invoice)
		frappe.set_user("checkout-mine@example.com")
		with self.assertRaises(InvoiceAlreadyPaid):
			start_invoice_payment(invoice)

	def make_partial_request(self, invoice: str, amount: float) -> str:
		"""An open request for part of the invoice, like the Summer Special's R1. Returns its log."""
		from frappe_paystack.api import make_payment_link

		frappe.set_user("Administrator")
		url = make_payment_link(frappe.get_doc("Sales Invoice", invoice), amount)
		frappe.set_user("checkout-mine@example.com")
		return url.rsplit("/", 1)[-1]

	def test_an_open_request_for_part_of_the_invoice_is_replaced_by_one_for_all_of_it(self):
		invoice = self.make_invoice(rate=375)
		partial_log = self.make_partial_request(invoice, 1)
		log = start_invoice_payment(invoice)["url"].rsplit("/", 1)[-1]
		self.assertEqual(frappe.db.get_value("Paystack Payment Log", log, "amount"), 375)
		partial_request = frappe.db.get_value("Paystack Payment Log", partial_log, "payment_request")
		self.assertEqual(frappe.db.get_value("Payment Request", partial_request, "docstatus"), 2)
		# The old link cannot take money that nothing would book any more
		self.assertTrue(frappe.get_doc("Paystack Payment Log", partial_log).is_expired())

	def test_an_open_link_paystack_already_took_is_booked_not_billed_again(self):
		invoice = self.make_invoice(rate=500)
		log = start_invoice_payment(invoice)["url"].rsplit("/", 1)[-1]
		self.paystack.record(log, "success", 500, {"reference": log})
		with self.assertRaises(InvoiceAlreadyPaid):
			start_invoice_payment(invoice)
		self.assertEqual(frappe.db.get_value("Sales Invoice", invoice, "outstanding_amount"), 0)

	def test_a_request_with_a_payment_in_progress_is_kept(self):
		invoice = self.make_invoice(rate=375)
		partial_log = self.make_partial_request(invoice, 1)
		self.paystack.record(partial_log, "ongoing", 1, {"reference": partial_log})
		start_invoice_payment(invoice)
		partial_request = frappe.db.get_value("Paystack Payment Log", partial_log, "payment_request")
		self.assertEqual(frappe.db.get_value("Payment Request", partial_request, "docstatus"), 1)
