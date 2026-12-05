"""An unpaid Pre-pay order loses its discount after the days to pay (spec 050)."""

from unittest.mock import patch

import frappe
from frappe.utils import add_days, nowdate
from frappe_paystack.utils import customer_emails

from portal.services import prepay_expiry, quote_accept, quote_link, quote_portal
from portal.tests.test_quote_page import EMAIL, QuotePageCase

PAYSTACK = "frappe_paystack.utils.attempts.paystack_transaction"
SETTINGS = "Evergro Portal Settings"


class TestPrepayExpiry(QuotePageCase):
	def setUp(self):
		super().setUp()
		frappe.db.set_single_value(SETTINGS, "prepay_unpaid_days", 7)
		patcher = patch(PAYSTACK, return_value=None)
		self.paystack = patcher.start()
		self.addCleanup(patcher.stop)

	def make_order(self, payment="prepay", days_ago=8, **kwargs):
		"""Accepted through the real checkout, so the order has its Payment Request and Payment Log."""
		quotation = self.make_quote(rate=6000, **kwargs)
		version = quote_portal.get_quote(self.customer, quotation.name)["termsVersion"]
		quote_portal.accept(self.customer, quotation.name, "Thandi", [], version, payment)
		frappe.set_user("Administrator")
		order = frappe.db.get_value("Sales Order Item", {"prevdoc_docname": quotation.name}, "parent")
		if payment == "prepay":
			frappe.db.set_value(
				"Sales Order", order, "custom_prepay_accepted_on", add_days(nowdate(), -days_ago)
			)
		return quotation, order

	def get_amendments(self, order):
		return frappe.get_all("Sales Order", {"amended_from": order}, pluck="name")

	def assert_untouched(self, order):
		prepay_expiry.remove_unpaid_discounts()
		self.assertEqual(frappe.db.get_value("Sales Order", order, "docstatus"), 1)
		self.assertEqual(self.get_amendments(order), [])

	def get_log(self, order):
		return frappe.db.get_value("Paystack Payment Log", {"linked_docname": order}, "name")

	def test_acceptance_marks_only_a_prepay_order(self):
		_, prepay = self.make_order(days_ago=0)
		frappe.set_user(EMAIL)
		_, deposit = self.make_order("deposit")
		self.assertEqual(
			str(frappe.db.get_value("Sales Order", prepay, "custom_prepay_accepted_on")), nowdate()
		)
		self.assertIsNone(frappe.db.get_value("Sales Order", deposit, "custom_prepay_accepted_on"))

	def test_an_unpaid_order_is_amended_at_full_price_once(self):
		quotation, name = self.make_order()
		self.assertEqual(frappe.db.get_value("Sales Order", name, "grand_total"), 5700)
		request = frappe.db.get_value("Payment Request", {"reference_name": name}, "name")
		log = self.get_log(name)
		self.assertTrue(request and log)
		# The quote ran out in the meantime
		frappe.db.set_value("Quotation", quotation.name, "valid_till", add_days(nowdate(), -1))
		with (
			patch.object(customer_emails, "is_switched_on", return_value=True),
			patch.object(customer_emails.frappe, "enqueue") as enqueue,
		):
			prepay_expiry.remove_unpaid_discounts()
			prepay_expiry.remove_unpaid_discounts()
		emails = [call for call in enqueue.call_args_list if "_email" in str(call.args[:1])]
		self.assertEqual(emails, [])
		self.assertEqual(frappe.db.get_value("Sales Order", name, "docstatus"), 2)
		[amended_name] = self.get_amendments(name)
		amended = frappe.get_doc("Sales Order", amended_name)
		self.assertEqual((amended.docstatus, amended.grand_total), (1, 6000))
		self.assertIsNone(amended.custom_prepay_accepted_on)
		self.assertEqual(sum(row.payment_amount for row in amended.payment_schedule), 6000)
		self.assertEqual(frappe.db.get_value("Payment Request", request, "docstatus"), 2)
		self.assertTrue(frappe.get_doc("Paystack Payment Log", log).is_expired())
		self.assertEqual(frappe.db.get_value("Quotation", quotation.name, "status"), "Ordered")
		self.assertIsNone(quote_link.get_open_deposit_url(quotation.name))
		for doctype, docname in (("Sales Order", amended_name), ("Quotation", quotation.name)):
			filters = {
				"reference_doctype": doctype,
				"reference_name": docname,
				"content": ["like", "%unpaid%"],
			}
			self.assertEqual(frappe.db.count("Comment", filters), 1)

	def test_the_days_to_pay_are_a_setting(self):
		_, name = self.make_order(days_ago=7)
		self.assert_untouched(name)
		frappe.db.set_single_value(SETTINGS, "prepay_unpaid_days", 0)
		self.assertEqual(prepay_expiry.get_expired_orders(), [])
		frappe.db.set_single_value(SETTINGS, "prepay_unpaid_days", 3)
		self.assertIn(name, prepay_expiry.get_expired_orders())

	def test_a_discount_staff_gave_is_left_alone(self):
		_, name = self.make_order("deposit")
		frappe.db.set_value("Sales Order", name, "additional_discount_percentage", 5)
		self.assert_untouched(name)

	def test_any_sign_of_money_keeps_the_order(self):
		_, name = self.make_order()
		log = self.get_log(name)
		frappe.db.set_value("Sales Order", name, "advance_paid", 1)
		self.assert_untouched(name)
		frappe.db.set_value("Sales Order", name, "advance_paid", 0)
		for values in ({"status": "Processed"}, {"status": "Needs Attention"}, {"amount_paid": 10}):
			before = frappe.db.get_value("Paystack Payment Log", log, list(values), as_dict=True)
			frappe.db.set_value("Paystack Payment Log", log, values)
			self.assert_untouched(name)
			frappe.db.set_value("Paystack Payment Log", log, before)
		# Paystack took the money and no webhook came, or is still processing it
		for status in ("success", "ongoing"):
			self.paystack.return_value = {"status": status}
			self.assert_untouched(name)

	def test_an_unallocated_receipt_from_the_customer_keeps_the_order(self):
		_, name = self.make_order()
		# An EFT booked on account, not against the order
		frappe.get_doc(
			{
				"doctype": "Payment Entry",
				"name": frappe.generate_hash(),
				"payment_type": "Receive",
				"party_type": "Customer",
				"party": self.customer,
				"unallocated_amount": 100,
				"posting_date": nowdate(),
			}
		).db_insert()
		self.assert_untouched(name)

	def test_a_frappe_paystack_without_the_email_switch_stops_the_job(self):
		_, name = self.make_order()
		with patch.object(customer_emails, "SKIP_EMAIL_FLAG", None):
			with self.assertRaisesRegex(frappe.ValidationError, "SKIP_EMAIL_FLAG"):
				prepay_expiry.remove_unpaid_discounts()
		self.assertEqual(frappe.db.get_value("Sales Order", name, "docstatus"), 1)

	def test_one_failing_order_does_not_stop_the_others(self):
		_, failing = self.make_order()
		frappe.set_user(EMAIL)
		_, other = self.make_order()
		failing_log = self.get_log(failing)

		def verify(company, reference):
			if reference == failing_log:
				raise ConnectionError("Paystack is down")

		self.paystack.side_effect = verify
		prepay_expiry.remove_unpaid_discounts()
		self.assertEqual(frappe.db.get_value("Sales Order", failing, "docstatus"), 1)
		self.assertEqual(len(self.get_amendments(other)), 1)
		self.assertTrue(frappe.db.exists("Error Log", {"reference_name": failing}))
