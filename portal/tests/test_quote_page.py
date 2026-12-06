"""The quotation page: Pre-pay, decline and reopen, the portal's ownership check and the Home card (spec 050)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.api import staff
from portal.patches import add_quote_decline_and_prepay
from portal.services import billing_events, quote_accept, quote_decline, quote_link, quote_portal
from portal.tests.test_offer_subscription import make_priced_property
from portal.tests.test_quote_link import PAYMENT_LINK, checkout, make_once_off_quote
from portal.tests.utils import get_type_keys, make_customer_with_login

EMAIL = "quote-page@example.com"
OTHER = "quote-page-other@example.com"
SETTINGS = "Evergro Portal Settings"


class QuotePageCase(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		add_quote_decline_and_prepay.execute()
		self.customer = make_customer_with_login(EMAIL, "Quote Page Customer")
		self.other = make_customer_with_login(OTHER, "Quote Page Other")
		for field, value in (
			("quote_deposit_percent", 50),
			("prepay_discount_percent", 5),
			("prepay_discount_minimum", 5000),
			("quote_approval_limit", 100000),
		):
			frappe.db.set_single_value(SETTINGS, field, value)
		frappe.set_user(EMAIL)

	def tearDown(self):
		frappe.set_user("Administrator")

	def make_quote(self, **kwargs):
		user = frappe.session.user
		frappe.set_user("Administrator")
		quotation = make_once_off_quote(self.customer, **kwargs)
		frappe.set_user(user)
		return quotation

	def accept(self, quotation, payment, ticked=()):
		version = quote_portal.get_quote(self.customer, quotation.name)["termsVersion"]
		with patch(PAYMENT_LINK, side_effect=checkout):
			return quote_portal.accept(
				self.customer, quotation.name, "Thandi", list(ticked), version, payment
			)


class TestPrepay(QuotePageCase):
	def test_above_the_minimum_the_whole_order_less_five_percent_is_paid(self):
		quotation = self.make_quote(optional_rates=[5000])
		result = self.accept(quotation, "prepay", [quotation.items[1].name])
		self.assertEqual(result["deposit"], 5700)

	def test_at_or_below_the_minimum_prepay_is_refused(self):
		quotation = self.make_quote(optional_rates=[4000])
		with self.assertRaises(quote_accept.QuoteNotAcceptable):
			self.accept(quotation, "prepay", [quotation.items[1].name])

	def test_a_deposit_has_no_discount(self):
		quotation = self.make_quote(optional_rates=[5000])
		result = self.accept(quotation, "deposit", [quotation.items[1].name])
		self.assertEqual(result["deposit"], 3000)


class TestPortalQuote(QuotePageCase):
	def test_the_owner_sees_the_payload(self):
		data = quote_portal.get_quote(self.customer, self.make_quote().name)
		self.assertEqual(list(data), get_type_keys("SharedQuote"))
		self.assertEqual(list(data["lines"][0]), get_type_keys("SharedQuoteLine"))
		self.assertEqual((data["kind"], data["lines"][0]["frequency"]), ("once", "once"))
		self.assertIn("download_pdf", data["pdfUrl"])

	def test_another_customer_is_refused_every_action(self):
		quotation = self.make_quote()
		for call in (
			lambda: quote_portal.get_quote(self.other, quotation.name),
			lambda: quote_portal.accept(self.other, quotation.name, "X", [], None, "deposit"),
			lambda: quote_portal.pay(self.other, quotation.name),
			lambda: quote_portal.decline(self.other, quotation.name, "Too expensive"),
			lambda: quote_portal.reopen(self.other, quotation.name),
			lambda: quote_portal.dismiss_card(self.other, quotation.name),
		):
			with self.assertRaises(frappe.PermissionError):
				call()


class TestAcceptName(QuotePageCase):
	def test_the_guest_gets_the_contact_and_the_portal_the_person_logged_in(self):
		quotation = self.make_quote()
		quotation.db_set("contact_display", "Sipho Contact", update_modified=False)
		key = quote_link.get_share_key(quotation)
		self.assertEqual(quote_link.get_shared_quote(quotation.name, key)["acceptName"], "Sipho Contact")
		self.assertEqual(
			quote_portal.get_quote(self.customer, quotation.name)["acceptName"],
			frappe.utils.get_fullname(EMAIL),
		)
		quotation.db_set("contact_display", "", update_modified=False)
		self.assertEqual(
			quote_link.get_shared_quote(quotation.name, key)["acceptName"], "Quote Page Customer"
		)


class TestDecline(QuotePageCase):
	def test_decline_marks_it_lost_with_the_reason_and_reopen_opens_it_again(self):
		quotation = self.make_quote()
		data = quote_portal.decline(self.customer, quotation.name, "Too expensive", "Next month")
		self.assertEqual((data["status"], data["canReopen"]), ("declined", True))
		doc = frappe.get_doc("Quotation", quotation.name)
		self.assertEqual(doc.status, "Lost")
		self.assertEqual([row.lost_reason for row in doc.lost_reasons], ["Too expensive"])
		data = quote_portal.reopen(self.customer, quotation.name)
		self.assertEqual(data["status"], "open")
		self.assertEqual(frappe.get_doc("Quotation", quotation.name).lost_reasons, [])

	def test_an_unknown_reason_an_accepted_and_an_expired_quote_are_refused(self):
		quotation = self.make_quote()
		with self.assertRaises(quote_decline.QuoteNotDeclinable):
			quote_portal.decline(self.customer, quotation.name, "Nope")
		self.accept(quotation, "deposit")
		with self.assertRaises(quote_decline.QuoteNotDeclinable):
			quote_portal.decline(self.customer, quotation.name, "Too expensive")
		declined = self.make_quote()
		quote_portal.decline(self.customer, declined.name, "Not needed now")
		frappe.db.set_value("Quotation", declined.name, "valid_till", add_days(nowdate(), -1))
		with self.assertRaises(quote_decline.QuoteNotDeclinable):
			quote_portal.reopen(self.customer, declined.name)

	def test_a_guest_declines_with_the_share_key(self):
		quotation = self.make_quote()
		key = quote_link.get_share_key(quotation)
		frappe.set_user("Guest")
		quote_decline.decline(quote_link.get_valid_quotation(quotation.name, key), "Wrong scope")
		self.assertEqual(quote_link.get_shared_quote(quotation.name, key)["status"], "declined")


class TestHomeCard(QuotePageCase):
	def test_the_newest_open_quote_shows_until_closed_or_declined(self):
		frappe.set_user("Administrator")
		frappe.db.set_value(
			"Quotation", {"party_name": self.customer, "status": "Open"}, "status", "Cancelled"
		)
		frappe.set_user(EMAIL)
		first, second = self.make_quote(), self.make_quote()
		self.assertEqual(quote_portal.get_open_quote_card(self.customer)["id"], second.name)
		quote_portal.dismiss_card(self.customer, second.name)
		self.assertEqual(quote_portal.get_open_quote_card(self.customer)["id"], first.name)
		quote_portal.decline(self.customer, first.name, "Too expensive")
		self.assertIsNone(quote_portal.get_open_quote_card(self.customer))


def get_ids(data) -> list[str]:
	return [line["id"] for line in data["lines"]]


class TestExtrasAfterAnswering(QuotePageCase):
	"""Only the extras that were added show once the quote is no longer open (spec 052)."""

	def test_an_accepted_once_off_quote_shows_the_added_extra_as_part_of_it(self):
		quotation = self.make_quote(optional_rates=[200, 300])
		required, taken, left = (row.name for row in quotation.items)
		self.accept(quotation, "deposit", [taken])
		data = quote_portal.get_quote(self.customer, quotation.name)
		self.assertEqual(get_ids(data), [required, taken])
		self.assertNotIn(left, get_ids(data))
		self.assertFalse(any(line["isOptional"] for line in data["lines"]))
		self.assertEqual(data["total"], 1200)

	def test_a_declined_and_an_expired_quote_show_no_extras_and_reopening_brings_them_back(self):
		quotation = self.make_quote(optional_rates=[200])
		required = quotation.items[0].name
		declined = quote_portal.decline(self.customer, quotation.name, "Too expensive")
		self.assertEqual(get_ids(declined), [required])
		self.assertEqual(len(quote_portal.reopen(self.customer, quotation.name)["lines"]), 2)
		frappe.db.set_value("Quotation", quotation.name, "valid_till", add_days(nowdate(), -1))
		expired = quote_portal.get_quote(self.customer, quotation.name)
		self.assertEqual((expired["status"], get_ids(expired)), ("closed", [required]))


class TestAcceptedMonthlyQuote(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_it_leaves_home_and_shows_only_what_the_plan_bills(self):
		customer, address = make_priced_property("quote-page-plan@example.com", "52 Plan Street")
		add_ons = ["SRV-PAVE-WEED-ADDON", "SRV-POOP-SCOOP-ADDON"]
		name = staff.make_quotation(address, "PKG-PREMIUM", "Weekly", add_ons)
		quotation = frappe.get_doc("Quotation", name)
		rows = {row.item_code: row for row in quotation.items}
		for item in add_ons:
			rows[item].custom_is_optional = 1
		quotation.valid_till = add_days(nowdate(), 30)
		quotation.save()
		quotation.submit()
		self.assertEqual(quote_portal.get_open_quote_card(customer)["id"], name)
		taken, left = (rows[item].name for item in add_ons)
		version = quote_portal.get_quote(customer, name)["termsVersion"]
		with patch("portal.services.quote_accept.invite_to_portal", return_value="Invited"):
			quote_portal.accept(customer, name, "Sipho", [taken], version, "deposit")
		self.assertIsNone(quote_portal.get_open_quote_card(customer))
		ids = get_ids(quote_portal.get_quote(customer, name))
		self.assertIn(taken, ids)
		self.assertNotIn(left, ids)


class TestQuoteSentWording(QuotePageCase):
	def get_message(self, item_group_is_package: bool) -> str:
		quotation = self.make_quote()
		with (
			patch("portal.services.offer_subscription.is_package", return_value=item_group_is_package),
			patch("portal.services.billing_events.notify") as notify,
		):
			billing_events.send_quote_sent(quotation)
		return notify.call_args.args[3]

	def test_only_a_monthly_plan_says_to_start_a_plan(self):
		self.assertIn("Accept it to start your plan.", self.get_message(True))
		self.assertIn("Accept it to book the work.", self.get_message(False))
