"""The one payment alert on Home (spec 073), worked out from the invoice and the payment log."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, add_to_date, getdate, now_datetime, nowdate

from portal.api import portal as portal_api
from portal.services import home, payment_alert
from portal.services.customer import switch_customer_for_session
from portal.tests.payment_utils import make_card, make_invoice, pay_invoice, receive_money
from portal.tests.utils import get_type_keys, make_customer_with_login

COMMERCIAL = "portal.services.payment_alert.is_commercial"
TODAY = "portal.services.payment_alert.nowdate"
LOG = "Paystack Payment Log"
EMAIL = "payment-alert@example.com"


def make_log(invoice: str, status: str, minutes_ago: int = 120, card: str | None = None) -> str:
	log = frappe.get_doc(
		{
			"doctype": LOG,
			"company": frappe.defaults.get_global_default("company"),
			"linked_doctype": "Sales Invoice",
			"linked_docname": invoice,
			"amount": 800,
			"currency": "ZAR",
			"status": status,
			"customer_authorization": card,
		}
	).insert(ignore_permissions=True)
	moment = add_to_date(now_datetime(), minutes=-minutes_ago)
	frappe.db.set_value(LOG, log.name, "modified", moment, update_modified=False)
	return log.name


class PaymentAlertCase(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		# A new customer each time, so no test sees another's money
		self.customer = make_customer_with_login(EMAIL, f"Alert {frappe.generate_hash(length=8)}")

	def tearDown(self):
		frappe.set_user("Administrator")

	def make_invoice(self, overdue: bool = True, customer: str | None = None, **values) -> str:
		"""Invoices left as they are made, so no Payment Log of the submit hides the alert."""
		invoice = make_invoice(
			customer or self.customer, days_ago=10 if overdue else 0, due_in=2 if overdue else 7, **values
		)
		age_logs(invoice)
		return invoice

	def alert(self, customer: str | None = None):
		return payment_alert.get_payment_alert(customer or self.customer)


def age_logs(invoice: str) -> None:
	"""Submitting may make a pay link at once; an hour later it is no longer in use."""
	for name in frappe.get_all(LOG, filters={"linked_docname": invoice}, pluck="name"):
		moment = add_to_date(now_datetime(), minutes=-120)
		frappe.db.set_value(LOG, name, "modified", moment, update_modified=False)


class TestWhenItShows(PaymentAlertCase):
	def test_nothing_without_an_invoice_or_before_the_due_date(self):
		self.assertIsNone(self.alert())
		self.make_invoice(overdue=False)
		self.assertIsNone(self.alert())

	def test_an_overdue_invoice_is_called_overdue_not_declined(self):
		invoice = self.make_invoice()
		alert = self.alert()
		self.assertEqual(sorted(alert), sorted(get_type_keys("PaymentAlert")))
		self.assertEqual(
			(alert["reason"], alert["count"], alert["invoice"], alert["amount"]), ("overdue", 1, invoice, 800)
		)

	def test_a_declined_card_shows_before_the_due_date(self):
		invoice = self.make_invoice(overdue=False)
		make_log(invoice, "Failed", card=make_card(self.customer))
		alert = self.alert()
		self.assertEqual((alert["reason"], alert["isCardDeclined"]), ("declined", True))

	def test_the_due_date_itself_is_not_overdue_and_the_day_after_midnight_is(self):
		invoice = self.make_invoice(overdue=False)
		due = frappe.db.get_value("Sales Invoice", invoice, "due_date")
		with patch(TODAY, return_value=str(due)):
			self.assertIsNone(self.alert())
		with patch(TODAY, return_value=str(add_days(getdate(due), 1))):
			self.assertEqual(self.alert()["reason"], "overdue")

	def test_it_goes_as_soon_as_the_invoice_is_paid(self):
		invoice = self.make_invoice()
		pay_invoice(invoice)
		self.assertIsNone(self.alert())

	def test_a_partly_paid_invoice_asks_for_the_rest_after_an_hour(self):
		invoice = self.make_invoice()
		entry = pay_invoice(invoice, 300)
		self.assertIsNone(self.alert())
		frappe.db.set_value(
			"Payment Entry Reference",
			{"parent": entry},
			"creation",
			add_to_date(now_datetime(), minutes=-120),
			update_modified=False,
		)
		self.assertEqual(self.alert()["amount"], 500)

	def test_money_on_its_way_hides_it(self):
		for status, minutes in (("Pending", 5), ("Processed", 500), ("Needs Attention", 500)):
			invoice = self.make_invoice()
			make_log(invoice, "Failed", card=None)
			log = make_log(invoice, status, minutes_ago=minutes)
			self.assertIsNone(self.alert(), status)
			frappe.db.delete(LOG, {"name": log})
			self.assertIsNotNone(self.alert(), status)
			frappe.db.set_value("Sales Invoice", invoice, "outstanding_amount", 0)

	def test_a_card_charge_with_no_answer_hides_it_however_old(self):
		invoice = self.make_invoice()
		make_log(invoice, "Pending", minutes_ago=500, card=make_card(self.customer))
		self.assertIsNone(self.alert())

	def test_an_abandoned_retry_leaves_the_decline_standing(self):
		invoice = self.make_invoice()
		make_log(invoice, "Failed", minutes_ago=300)
		make_log(invoice, "Pending", minutes_ago=90)
		self.assertEqual(self.alert()["reason"], "declined")

	def test_money_after_the_decline_makes_it_overdue_again(self):
		invoice = self.make_invoice()
		make_log(invoice, "Failed", minutes_ago=300)
		make_log(invoice, "Completed", minutes_ago=200)
		self.assertEqual(self.alert()["reason"], "overdue")

	def test_unallocated_money_that_covers_it_hides_it(self):
		self.make_invoice()
		receive_money(self.customer, 800)
		self.assertIsNone(self.alert())


class TestAmendedAndCredited(PaymentAlertCase):
	def test_a_cancelled_invoice_is_left_out_and_the_amendment_keeps_the_decline(self):
		first = self.make_invoice()
		make_log(first, "Failed")
		doc = frappe.get_doc("Sales Invoice", first)
		doc.flags.ignore_links = True
		doc.cancel()
		self.assertIsNone(self.alert())
		amended = frappe.copy_doc(doc)
		amended.amended_from = first
		amended.docstatus = 0
		amended.set_posting_time = 1
		amended.posting_date = doc.posting_date
		amended.due_date = doc.due_date
		amended.payment_terms_template = None
		amended.set("payment_schedule", [{"due_date": doc.due_date, "invoice_portion": 100}])
		amended.insert(ignore_permissions=True)
		amended.submit()
		age_logs(amended.name)
		self.assertEqual(amended.name, f"{first}-1")
		alert = self.alert()
		self.assertEqual((alert["invoice"], alert["reason"]), (amended.name, "declined"))

	def test_a_full_credit_note_ends_it_either_way_it_is_booked(self):
		from erpnext.accounts.doctype.sales_invoice.sales_invoice import make_sales_return

		for own_balance in (0, 1):
			invoice = self.make_invoice()
			credit = make_sales_return(invoice)
			credit.update_outstanding_for_self = own_balance
			credit.insert(ignore_permissions=True)
			credit.submit()
			self.assertIsNone(self.alert(), own_balance)


class TestWhoSeesIt(PaymentAlertCase):
	def test_two_invoices_are_counted_and_open_no_single_one(self):
		self.make_invoice(rate=800)
		self.make_invoice(rate=200)
		alert = self.alert()
		self.assertEqual((alert["count"], alert["invoice"], alert["amount"]), (2, None, 1000))

	def test_an_eft_customer_is_never_told_of_a_card(self):
		invoice = self.make_invoice(overdue=False)
		make_log(invoice, "Failed", card=make_card(self.customer))
		with patch(COMMERCIAL, return_value=True):
			self.assertIsNone(self.alert())
			late = self.make_invoice()
			make_log(late, "Failed")
			alert = self.alert()
		self.assertEqual(
			(alert["reason"], alert["isCardDeclined"], alert["isByTransfer"]), ("overdue", False, True)
		)

	def test_one_login_sees_only_the_active_customer(self):
		other = make_customer_with_login(EMAIL, f"Alert other {frappe.generate_hash(length=8)}")
		mine = self.make_invoice()
		self.make_invoice(customer=other)
		self.make_invoice(customer=other)
		frappe.set_user(EMAIL)
		switch_customer_for_session(self.customer)
		self.assertEqual(portal_api.get_home()["paymentAlert"]["invoice"], mine)
		switch_customer_for_session(other)
		self.assertEqual(home.get_home(other)["paymentAlert"]["count"], 2)

	def test_another_customers_invoice_cannot_be_paid_through_the_alert_link(self):
		stranger = make_customer_with_login("alert-stranger@example.com", "Alert Stranger")
		theirs = self.make_invoice(customer=stranger)
		frappe.set_user(EMAIL)
		with self.assertRaises(frappe.DoesNotExistError):
			portal_api.start_invoice_payment(theirs)
