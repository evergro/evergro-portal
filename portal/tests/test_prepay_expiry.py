"""An unpaid Pre-pay order loses its discount after the days to pay (spec 050)."""

from unittest.mock import patch

import frappe
from frappe.utils import add_days, nowdate
from frappe_paystack.utils import customer_emails

from portal.api import promo
from portal.services import (
	customer_notifications,
	message_blocks,
	notifications,
	prepay_balance,
	prepay_expiry,
	quote_accept,
	quote_decline,
	quote_link,
	quote_portal,
)
from portal.tests.test_quote_page import EMAIL, QuotePageCase
from portal.tests.utils import get_type_keys

PAYSTACK = "frappe_paystack.utils.attempts.paystack_transaction"
SETTINGS = "Evergro Portal Settings"


class PrepayCase(QuotePageCase):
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


class TestPrepayExpiry(PrepayCase):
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
		# frappe_paystack's own payment link email is not queued
		emails = [call for call in enqueue.call_args_list if "_emails." in str(call.args[:1])]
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


class TestLapsedPayment(PrepayCase):
	"""After the discount lapsed, the same quote link takes the full price."""

	def lapse(self, **values):
		quotation, name = self.make_order()
		if values:
			frappe.db.set_value("Quotation", quotation.name, values)
		prepay_expiry.remove_unpaid_discounts()
		[amended] = self.get_amendments(name)
		return quotation, amended

	def get_requests(self, order):
		return frappe.get_all("Payment Request", {"reference_name": order, "docstatus": 1}, pluck="name")

	def get_emails(self, order):
		filters = {"reference_doctype": "Sales Order", "reference_name": order}
		return frappe.get_all("Communication", filters, ["content", "recipients"])

	def get_key_after_expiry(self, quotation):
		"""The quote and its key ran out yesterday."""
		key = quote_link.get_share_key(quotation)
		yesterday = add_days(nowdate(), -1)
		frappe.db.set_value("Quotation", quotation.name, "valid_till", yesterday)
		frappe.db.set_value("Document Share Key", {"key": key}, "expires_on", yesterday)
		return key

	def test_the_customer_is_told_once_with_the_quote_link(self):
		frappe.db.set_value("Customer", self.customer, "email_id", EMAIL)
		quotation, amended = self.lapse()
		prepay_expiry.remove_unpaid_discounts()
		[email] = self.get_emails(amended)
		self.assertEqual(email.recipients, EMAIL)
		self.assertIn(f"/quote/{quotation.name}?key=", email.content)
		total = frappe.db.get_value("Sales Order", amended, "grand_total")
		self.assertIn(message_blocks.get_money(total), email.content)
		# Only this order's: the checkout commits, so earlier tests' rows stay
		filters = {"type": "Pre-pay Lapsed", "for_user": EMAIL, "document_name": amended}
		self.assertEqual(
			frappe.get_all("Notification Log", filters, pluck="link"), [f"/portal/quotes/{quotation.name}"]
		)

	def test_invoice_emails_switched_off_sends_no_email(self):
		frappe.db.set_value("Customer", self.customer, "email_id", EMAIL)
		frappe.set_user("Administrator")
		notifications.save_settings(self.customer, "email", {"invoices": False})
		frappe.set_user(EMAIL)
		_, amended = self.lapse()
		self.assertEqual(self.get_emails(amended), [])

	def test_the_full_price_is_paid_with_one_link_however_often_the_page_loads(self):
		quotation, amended = self.lapse()
		data = quote_portal.get_quote(self.customer, quotation.name)
		data = quote_portal.get_quote(self.customer, quotation.name)
		self.assertEqual(list(data), get_type_keys("SharedQuote"))
		self.assertEqual(
			(data["status"], data["lapsedBalance"], data["depositUrl"]), ("accepted", 6000, None)
		)
		self.assertEqual(self.get_requests(amended), [])
		frappe.set_user(EMAIL)
		first = quote_portal.pay(self.customer, quotation.name)
		self.assertEqual(quote_portal.pay(self.customer, quotation.name), first)
		[request] = self.get_requests(amended)
		self.assertEqual(frappe.db.get_value("Payment Request", request, "grand_total"), 6000)
		self.assertTrue(first["url"].startswith("/paystack-checkout/"))

	def test_an_expired_checkout_link_is_replaced(self):
		quotation, amended = self.lapse()
		frappe.set_user(EMAIL)
		first = quote_portal.pay(self.customer, quotation.name)
		frappe.db.set_value(
			"Paystack Payment Log", first["url"].rsplit("/", 1)[-1], "expires_at", add_days(nowdate(), -1)
		)
		second = quote_portal.pay(self.customer, quotation.name)
		self.assertNotEqual(second, first)
		self.assertEqual(len(self.get_requests(amended)), 1)

	def test_an_expired_link_still_pays_but_accepts_nothing(self):
		quotation, amended = self.lapse()
		key = self.get_key_after_expiry(quotation)
		frappe.set_user("Guest")
		data = promo.get_shared_quote(quotation.name, key)
		self.assertEqual((data["status"], data["lapsedBalance"], data["pdfUrl"]), ("accepted", 6000, None))
		self.assertTrue(prepay_balance.pay(quotation.name)["url"])
		for call in (
			lambda: quote_accept.accept(quotation.name, key, "Thandi", [], data["termsVersion"]),
			lambda: quote_decline.decline(quotation, "Too expensive"),
			lambda: quote_decline.reopen(quotation),
		):
			with self.assertRaises(frappe.ValidationError):
				call()
		# Paid: the link has nothing left to do and is expired like any other
		frappe.set_user("Administrator")
		frappe.db.set_value("Sales Order", amended, "advance_paid", 6000)
		with self.assertRaises(quote_link.InvalidQuoteLink):
			quote_link.get_shared_quote(quotation.name, key)
		with self.assertRaises(prepay_balance.NothingToPay):
			prepay_balance.pay(quotation.name)

	def test_a_staff_amendment_of_the_new_order_can_still_be_paid(self):
		_, amended = self.lapse()
		self.assertTrue(prepay_balance.has_lapsed_prepay(amended))

	def test_a_later_staff_amendment_is_the_price_shown_everywhere(self):
		frappe.db.set_value("Customer", self.customer, "email_id", EMAIL)
		quotation, amended = self.lapse()
		old = frappe.get_doc("Sales Order", amended)
		old.cancel()
		newest = frappe.copy_doc(old)
		newest.update({"amended_from": old.name, "docstatus": 0, "status": "Draft"})
		newest.items[0].rate = 6500
		newest.set("payment_schedule", [])
		newest.flags[prepay_expiry.get_skip_email_flag()] = True
		newest.insert(ignore_permissions=True)
		newest.submit()
		frappe.set_user(EMAIL)
		data = quote_portal.get_quote(self.customer, quotation.name)
		self.assertEqual(data["lapsedBalance"], 6500)
		self.assertEqual(self.get_requests(newest.name), [])
		link = quote_portal.pay(self.customer, quotation.name)["url"].rsplit("/", 1)[-1]
		self.assertEqual(frappe.db.get_value("Paystack Payment Log", link, "linked_docname"), newest.name)
		self.assertEqual(frappe.db.get_value("Paystack Payment Log", link, "amount"), 6500)
		# The old notification row says the full price of the newest order and is not rewritten
		items = customer_notifications.get_list(EMAIL)["items"]
		row = next(
			item for item in items if item["kind"] == "pre_pay_lapsed" and quotation.name in item["body"]
		)
		self.assertIn("6" + chr(0xA0) + "500,00", row["body"])
		stored = frappe.db.get_value(
			"Notification Log", {"document_name": old.name, "type": "Pre-pay Lapsed"}, "email_content"
		)
		self.assertIn("6" + chr(0xA0) + "000,00", stored)

	def test_a_deposit_order_has_no_balance_to_pay(self):
		quotation, _ = self.make_order("deposit")
		self.assertIsNone(prepay_balance.get_balance(quotation.name))
