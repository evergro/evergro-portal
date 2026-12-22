"""A document that was cancelled and amended shows its newest version everywhere (spec 053)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import flt
from frappe_paystack.utils.late_fee_amendment import amend_with_late_fee

from portal.api import portal as portal_api
from portal.services import (
	amendments,
	billing_day,
	billing_events,
	customer_notifications,
	notification_events,
)
from portal.tests.payment_utils import VERIFY, FakePaystack, get_customer, make_invoice

INVOICE = "Sales Invoice"
MINE = "amend-mine@example.com"
# The amended total, written as the portal writes rand: a no-break space keeps it on one line
TOTAL = "1" + chr(0xA0) + "100,00"


class AmendmentCase(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.customer = get_customer(MINE, "Amend Mine")
		cls.other = get_customer("amend-theirs@example.com", "Amend Theirs")

	def setUp(self):
		paystack = FakePaystack()
		verify = patch(VERIFY, side_effect=paystack.verify)
		verify.start()
		self.addCleanup(verify.stop)
		# Paystack is never asked, and the late fee is amended without a gateway
		asked = patch("frappe_paystack.utils.late_fee_amendment.last_transaction", return_value=None)
		asked.start()
		self.addCleanup(asked.stop)
		frappe.set_user("Administrator")
		self.addCleanup(frappe.set_user, "Administrator")

	def make_chain(self, length: int, customer: str | None = None, rate: float = 1000) -> list[str]:
		"""An invoice and `length` amendments, each with one more late fee. Returns every name, oldest first."""
		names = [make_invoice(customer or self.customer, rate=rate, days_ago=20)]
		for _ in range(length):
			amended = amend_with_late_fee(frappe.get_doc(INVOICE, names[-1]), 10)
			names.append(amended.name)
		return names


class TestLatestVersion(AmendmentCase):
	def test_an_invoice_nobody_amended_is_its_own_latest(self):
		[name] = self.make_chain(0)
		self.assertEqual(amendments.get_latest_version(INVOICE, name), name)

	def test_a_chain_of_one_two_and_three_amendments_ends_at_the_last(self):
		for length in (1, 2, 3):
			names = self.make_chain(length)
			self.assertEqual(names[-1], f"{names[0]}-{length}")
			for name in names:
				self.assertEqual(amendments.get_latest_version(INVOICE, name), names[-1], (length, name))

	def test_a_cancelled_tip_gives_way_to_the_newest_submitted_version(self):
		first, second, third = self.make_chain(2)
		# Staff cancelled the tip and amended nothing
		frappe.get_doc(INVOICE, third).cancel()
		frappe.db.set_value(INVOICE, second, "docstatus", 1)
		for name in (first, second, third):
			self.assertEqual(amendments.get_latest_version(INVOICE, name), second)

	def test_only_the_amended_from_links_count_never_the_name(self):
		first = make_invoice(self.customer)
		second = make_invoice(self.customer)
		frappe.db.set_value(INVOICE, second, "amended_from", None)
		self.assertEqual(amendments.get_latest_version(INVOICE, first), first)

	def test_a_draft_amendment_is_never_shown(self):
		names = self.make_chain(1)
		frappe.db.set_value(INVOICE, names[1], "docstatus", 0)
		self.assertEqual(amendments.get_latest_version(INVOICE, names[0]), names[0])

	def test_another_customers_invoice_is_refused_and_so_is_a_newest_that_is_theirs(self):
		theirs = self.make_chain(1, self.other)
		with self.assertRaises(frappe.DoesNotExistError):
			amendments.get_owned_latest_version(INVOICE, theirs[0], self.customer)
		mine = self.make_chain(1)
		frappe.db.set_value(INVOICE, mine[1], "customer", self.other)
		with self.assertRaises(frappe.DoesNotExistError):
			amendments.get_owned_latest_version(INVOICE, mine[0], self.customer)


class TestPaymentsApi(AmendmentCase):
	def test_the_old_name_opens_the_checkout_of_the_newest_invoice_with_the_fee(self):
		names = self.make_chain(1)
		frappe.set_user(MINE)
		result = portal_api.start_invoice_payment(names[0])
		self.assertEqual(sorted(result), ["invoice", "url"])
		self.assertEqual(result["invoice"], names[1])
		log = frappe.get_doc("Paystack Payment Log", result["url"].rsplit("/", 1)[-1])
		self.assertEqual((log.linked_docname, flt(log.amount)), (names[1], 1100))
		request = frappe.db.get_value(
			"Payment Request", {"reference_name": names[1], "docstatus": 1}, "grand_total"
		)
		self.assertEqual(request, 1100)
		self.assertFalse(frappe.db.exists("Payment Request", {"reference_name": names[0], "docstatus": 1}))

	def test_the_checkout_page_lists_the_late_fee_as_its_own_line(self):
		from frappe_paystack.utils.checkout import order_lines

		names = self.make_chain(1)
		lines = order_lines(frappe.get_doc(INVOICE, names[1]))
		self.assertEqual([line["name"] for line in lines][-1], "Late Fee")
		self.assertEqual(lines[-1]["amount"], 100)

	def test_the_download_is_the_newest_invoice(self):
		names = self.make_chain(2)
		frappe.set_user(MINE)
		with patch("portal.services.payments.frappe.get_print", return_value=b"pdf") as get_print:
			portal_api.download_invoice(names[0])
		self.assertEqual(get_print.call_args.args[:2], (INVOICE, names[2]))
		self.assertEqual(frappe.local.response.filename, f"{names[2]}.pdf")

	def test_another_customers_chain_is_refused_by_both_methods(self):
		theirs = self.make_chain(1, self.other)
		frappe.set_user(MINE)
		for method in (portal_api.start_invoice_payment, portal_api.download_invoice):
			for name in theirs:
				with self.assertRaises(frappe.DoesNotExistError):
					method(name)

	def test_the_transactions_list_has_the_amended_invoice_and_not_the_cancelled_one(self):
		names = self.make_chain(1)
		frappe.set_user(MINE)
		rows = {row["id"]: row for row in portal_api.get_transactions()}
		self.assertNotIn(names[0], rows)
		self.assertEqual(rows[names[1]]["amount"], 1100)


class TestNotifications(AmendmentCase):
	def setUp(self):
		super().setUp()
		frappe.db.delete("Notification Log", {"for_user": MINE})

	def get_items(self) -> dict:
		return {item["kind"]: item for item in customer_notifications.get_list(MINE)["items"]}

	def test_an_old_row_follows_the_amendment_and_is_not_rewritten(self):
		[name] = self.make_chain(0)
		issued = frappe.get_doc(INVOICE, name)
		notification_events.send_invoice_issued(issued)
		before = frappe.get_all("Notification Log", {"for_user": MINE}, ["name", "link", "email_content"])
		amended = amend_with_late_fee(frappe.get_doc(INVOICE, name), 10)

		row = self.get_items()["invoice_issued"]
		self.assertEqual(row["link"], f"/portal/account/payments/checkout?invoice={amended.name}")
		self.assertIn(amended.name, row["body"])
		self.assertIn(TOTAL, row["body"])
		after = frappe.get_all(
			"Notification Log",
			{"for_user": MINE, "type": "Invoice Issued"},
			["name", "link", "email_content"],
		)
		self.assertEqual(before[0].link, after[0].link)
		self.assertEqual(before[0].email_content, after[0].email_content)

	def test_the_late_fee_has_its_own_notification_with_the_fee_and_the_total(self):
		[name] = self.make_chain(0)
		amended = amend_with_late_fee(frappe.get_doc(INVOICE, name), 10)
		row = self.get_items()["invoice_overdue"]
		self.assertEqual(row["title"], "Late fee added")
		self.assertIn("R100,00", row["body"])
		self.assertIn(TOTAL, row["body"])
		self.assertEqual(row["link"], f"/portal/account/payments/checkout?invoice={amended.name}")

	def test_an_amendment_is_not_announced_as_a_new_invoice(self):
		[name] = self.make_chain(0)
		amend_with_late_fee(frappe.get_doc(INVOICE, name), 10)
		self.assertEqual(frappe.db.count("Notification Log", {"for_user": MINE, "type": "Invoice Issued"}), 1)

	def test_an_old_dunning_row_shows_the_late_fee_of_the_amended_invoice(self):
		[name] = self.make_chain(0)
		customer_notifications.notify(
			self.customer,
			"Invoice Overdue",
			"Invoice 3 days overdue",
			f"{name} for R1 000,00 is 3 days overdue.",
			notification_events.get_checkout_link(name),
			("Dunning", "DUNN-TEST-1"),
		)
		amended = amend_with_late_fee(frappe.get_doc(INVOICE, name), 10)
		rows = [
			item
			for item in customer_notifications.get_list(MINE)["items"]
			if item["kind"] == "invoice_overdue"
		]
		self.assertEqual(len(rows), 2)
		for row in rows:
			self.assertEqual(row["title"], "Late fee added")
			self.assertTrue(row["link"].endswith(f"invoice={amended.name}"))

	def test_a_payment_failed_row_follows_to_the_amended_total(self):
		[name] = self.make_chain(0)
		customer_notifications.notify(
			self.customer,
			"Payment Failed",
			"Payment failed",
			billing_events.get_payment_failed_text(name, 1000),
			notification_events.get_checkout_link(name),
			("Paystack Payment Log", "LOG-TEST-1"),
		)
		amended = amend_with_late_fee(frappe.get_doc(INVOICE, name), 10)
		row = self.get_items()["payment_failed"]
		self.assertIn(amended.name, row["body"])
		self.assertIn(TOTAL, row["body"])

	def test_a_new_link_is_made_from_the_newest_name(self):
		names = self.make_chain(2)
		self.assertTrue(notification_events.get_checkout_link(names[0]).endswith(f"invoice={names[2]}"))

	def test_a_quote_row_opens_the_newest_quote(self):
		customer_notifications.notify(
			self.customer,
			"Quote Sent",
			"Your quote is ready",
			"Your custom quote QTN-X is ready.",
			"/portal/quotes/QTN-X",
			("Quotation", "QTN-X"),
		)
		self.assertEqual(self.get_items()["quote_sent"]["link"], "/portal/quotes/QTN-X")


class TestHooksSkipAmendments(AmendmentCase):
	def test_the_billing_day_and_discounts_do_not_touch_an_amendment(self):
		from portal.services import birthday_month, first_invoice_discount

		invoice = frappe.get_doc(
			{"doctype": INVOICE, "customer": self.customer, "subscription": "SUB-X", "due_date": "2026-01-01"}
		)
		invoice.amended_from = "ACC-SINV-X"
		before = (invoice.due_date, len(invoice.items))
		with patch.object(billing_day, "get_billing_day", side_effect=AssertionError("asked")):
			billing_day.apply_billing_day(invoice)
		with patch.object(
			first_invoice_discount.offer_subscription,
			"get_months_per_invoice",
			side_effect=AssertionError("asked"),
		):
			first_invoice_discount.apply_discounts(invoice)
			first_invoice_discount.apply_year_discount(invoice)
			first_invoice_discount.clear_discounts(invoice)
		with patch.object(birthday_month, "get_birthday", side_effect=AssertionError("asked")):
			birthday_month.apply_birthday_discount(invoice)
		self.assertEqual(before, (invoice.due_date, len(invoice.items)))

	def test_a_referral_reward_is_not_repeated_for_an_amendment(self):
		invoice = frappe._dict(
			is_return=0, amended_from="X", subscription="SUB-X", discount_amount=10, customer=self.customer
		)
		with patch.object(
			billing_events.referrals, "get_discount_percent", side_effect=AssertionError("asked")
		):
			billing_events.send_referral_reward(invoice)
