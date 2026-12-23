"""The quote link page: the guest link, accepting, optional lines and the deposit (spec 035 Phases 1 and 2)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from portal.api import promo, staff
from portal.services import quote_accept, quote_link, quote_print
from portal.tests.test_offer_subscription import make_priced_property, make_submitted_quote
from portal.tests.test_quote_follow_up import make_item
from portal.tests.utils import get_type_keys, make_customer_with_login, make_user

EMAIL = "quote-link@example.com"
SETTINGS = "Evergro Portal Settings"
PAYMENT_LINK = "portal.services.quote_accept.make_payment_link_for_owner"


TERMS = "<p>Paid within 7 days.</p><script>alert(1)</script>"


def make_once_off_quote(
	customer: str,
	optional_rates=(),
	valid_days: int = 30,
	submit: bool = True,
	terms: str = TERMS,
	rate: float = 1000,
):
	items = [{"item_code": make_item(), "qty": 1, "rate": rate, "description": "Clear the back garden"}]
	items += [
		{
			"item_code": make_item(),
			"qty": 1,
			"rate": rate,
			"description": f"Extra {rate}",
			"custom_is_optional": 1,
		}
		for rate in optional_rates
	]
	doc = frappe.get_doc(
		{
			"doctype": "Quotation",
			"quotation_to": "Customer",
			"party_name": customer,
			"company": frappe.db.get_single_value("Global Defaults", "default_company"),
			"transaction_date": nowdate(),
			"valid_till": add_days(nowdate(), valid_days),
			"terms": terms,
			"items": items,
		}
	).insert(ignore_permissions=True)
	if submit:
		doc.submit()
	return doc


def get_key(name: str) -> str:
	return quote_link.get_share_key(frappe.get_doc("Quotation", name))


def checkout(order, amount):
	return f"http://evergro.local/paystack-checkout/log-{order.name}-{amount}"


class TestQuoteLink(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.customer = make_customer_with_login(EMAIL, "Quote Link Customer")

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_submit_makes_a_key_valid_until_the_valid_till_date(self):
		quotation = make_once_off_quote(self.customer)
		row = frappe.db.get_value(
			"Document Share Key", {"reference_docname": quotation.name}, ["key", "expires_on"], as_dict=True
		)
		self.assertEqual(str(row.expires_on), str(quotation.valid_till))
		self.assertEqual(get_key(quotation.name), row.key)

	def test_a_valid_key_shows_the_quote_with_clean_terms(self):
		quotation = make_once_off_quote(self.customer, optional_rates=[200])
		frappe.set_user("Guest")
		data = promo.get_shared_quote(quotation.name, get_key(quotation.name))
		self.assertEqual(data["name"], quotation.name)
		self.assertEqual(data["total"], 1000)
		self.assertEqual([line["isOptional"] for line in data["lines"]], [False, True])
		self.assertEqual(data["lines"][0]["description"], "Clear the back garden")
		self.assertNotIn("<script", data["terms"])
		self.assertEqual(data["status"], "open")
		self.assertEqual(list(data), get_type_keys("SharedQuote"))
		self.assertEqual(list(data["lines"][0]), get_type_keys("SharedQuoteLine"))

	def test_a_list_typed_in_desk_reads_as_a_sentence(self):
		"""Tags alone stripped, a list ran together: "TrimmingBlowing Hard surfaces" (found on a copy of production)."""
		text = quote_print.get_line_text(
			'<div class="ql-editor"><ol><li><span></span>Mowing &amp; Trimming</li><li>Blowing</li></ol><p><br></p></div>'
		)
		self.assertEqual(text, "Mowing & Trimming, Blowing")
		self.assertEqual(
			quote_print.get_line_text("<p>Clear <b>the</b> yard.</p><p>Take it away</p>"),
			"Clear the yard. Take it away",
		)
		self.assertEqual(quote_print.get_line_text(None), "")

	def test_wrong_missing_expired_and_other_keys_say_the_same(self):
		quotation = make_once_off_quote(self.customer)
		other = make_once_off_quote(self.customer)
		expired = make_once_off_quote(self.customer)
		expired_key = get_key(expired.name)
		frappe.db.set_value("Document Share Key", {"key": expired_key}, "expires_on", add_days(nowdate(), -1))
		draft = make_once_off_quote(self.customer, submit=False)
		cases = [
			(quotation.name, "wrong"),
			(quotation.name, ""),
			(quotation.name, get_key(other.name)),
			(expired.name, expired_key),
			(draft.name, draft.get_document_share_key()),
		]
		frappe.set_user("Guest")
		for name, key in cases:
			with self.subTest(name=name):
				with self.assertRaises(quote_link.InvalidQuoteLink) as error:
					quote_link.get_shared_quote(name, key)
				self.assertEqual(str(error.exception), "This link is not valid.")

	def test_deleting_a_quote_deletes_its_keys(self):
		draft = make_once_off_quote(self.customer, submit=False)
		draft.get_document_share_key()
		frappe.delete_doc("Quotation", draft.name, force=True, ignore_permissions=True)
		self.assertFalse(frappe.db.exists("Document Share Key", {"reference_docname": draft.name}))

	def test_a_key_of_an_earlier_quote_with_the_same_name_opens_nothing(self):
		quotation = make_once_off_quote(self.customer)
		old_key = get_key(quotation.name)
		frappe.db.set_value("Document Share Key", {"key": old_key}, "creation", add_days(nowdate(), -3))
		frappe.db.set_value("Quotation", quotation.name, "creation", add_days(nowdate(), -1))
		frappe.set_user("Guest")
		with self.assertRaises(quote_link.InvalidQuoteLink):
			quote_link.get_shared_quote(quotation.name, old_key)

	def test_the_guest_methods_are_rate_limited(self):
		for method in (promo.get_shared_quote, promo.accept_shared_quote):
			self.assertIn(method, frappe.guest_methods)
			self.assertTrue(hasattr(method, "__wrapped__"), "rate_limit wraps the method")


class TestStaffCopiesTheLink(FrappeTestCase):
	"""Copy quote link in Desk (spec 052)."""

	def setUp(self):
		frappe.set_user("Administrator")
		self.customer = make_customer_with_login(EMAIL, "Quote Link Customer")
		self.staff = make_user("quote-link-staff@example.com")
		frappe.get_doc("User", self.staff).add_roles("Sales User")

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_staff_get_the_link_that_opens_the_quote(self):
		name = make_once_off_quote(self.customer).name
		frappe.set_user(self.staff)
		link = staff.get_quote_link(name)
		self.assertIn(f"/quote/{name}?key=", link)
		self.assertEqual(quote_link.get_shared_quote(name, link.split("key=")[1])["name"], name)

	def test_a_customer_is_refused(self):
		name = make_once_off_quote(self.customer).name
		frappe.set_user(EMAIL)
		with self.assertRaises(frappe.PermissionError):
			staff.get_quote_link(name)

	def test_a_draft_has_no_link(self):
		name = make_once_off_quote(self.customer, submit=False).name
		frappe.set_user(self.staff)
		with self.assertRaises(frappe.ValidationError):
			staff.get_quote_link(name)


class TestAcceptOnceOff(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.customer = make_customer_with_login(EMAIL, "Quote Link Customer")
		frappe.db.set_single_value(SETTINGS, "quote_deposit_percent", 50)
		frappe.db.set_single_value(SETTINGS, "quote_deposit_threshold", 1000)

	def tearDown(self):
		frappe.set_user("Administrator")

	def accept(self, quotation, optional_lines=(), name="Thandi Mokoena"):
		data = quote_link.get_shared_quote(quotation.name, get_key(quotation.name))
		frappe.set_user("Guest")
		with patch(PAYMENT_LINK, side_effect=checkout):
			return quote_accept.accept(
				quotation.name, get_key(quotation.name), name, list(optional_lines), data["termsVersion"]
			)

	def test_one_ticked_extra_goes_on_the_order_and_the_other_does_not(self):
		quotation = make_once_off_quote(self.customer, optional_rates=[200, 300])
		ticked = quotation.items[1].name
		result = self.accept(quotation, [ticked])
		frappe.set_user("Administrator")
		order = frappe.get_doc(
			"Sales Order", {"customer": self.customer, "docstatus": 1, "grand_total": 1200}
		)
		self.assertEqual(
			sorted(item.quotation_item for item in order.items), sorted([quotation.items[0].name, ticked])
		)
		self.assertEqual(frappe.db.get_value("Quotation", quotation.name, "status"), "Ordered")
		self.assertEqual(result["next"], "deposit")
		self.assertEqual(result["deposit"], 600)
		self.assertTrue(result["url"].endswith(f"log-{order.name}-600.0"))
		comment = frappe.get_all(
			"Comment", filters={"reference_name": quotation.name, "comment_type": "Comment"}, pluck="content"
		)[0]
		self.assertIn("Thandi Mokoena", comment)
		self.assertIn(offers_version(quotation), comment)
		self.assertIn("Extra 200", comment)

	def set_threshold(self, value=5000):
		frappe.db.set_single_value(SETTINGS, "quote_deposit_threshold", value)

	def test_exactly_the_threshold_is_paid_in_full(self):
		self.set_threshold()
		result = self.accept(make_once_off_quote(self.customer, rate=5000))
		self.assertEqual(result["deposit"], 5000)

	def test_just_above_the_threshold_takes_the_deposit_percent(self):
		self.set_threshold()
		result = self.accept(make_once_off_quote(self.customer, rate=5000.5))
		self.assertEqual(result["deposit"], 2500.25)

	def test_the_threshold_and_percent_come_from_the_settings(self):
		self.set_threshold(800)
		frappe.db.set_single_value(SETTINGS, "quote_deposit_percent", 30)
		result = self.accept(make_once_off_quote(self.customer, rate=1000))
		self.assertEqual(result["deposit"], 300)

	def test_the_shared_quote_carries_the_threshold(self):
		self.set_threshold()
		quotation = make_once_off_quote(self.customer)
		data = quote_link.get_shared_quote(quotation.name, get_key(quotation.name))
		self.assertEqual(data["depositThreshold"], 5000)

	def test_a_quote_of_ordinary_items_has_no_plan_options_and_makes_a_sales_order_only(self):
		quotation = make_once_off_quote(self.customer, rate=900, optional_rates=[100])
		data = quote_link.get_shared_quote(quotation.name, get_key(quotation.name))
		self.assertEqual(data["choices"], [])
		self.assertEqual(data["total"], 900)
		self.assertTrue(any(line["isOptional"] for line in data["lines"]))
		result = self.accept(quotation)
		frappe.set_user("Administrator")
		self.assertEqual(result["deposit"], 900)
		self.assertTrue(frappe.db.exists("Sales Order", {"customer": self.customer, "docstatus": 1}))
		self.assertFalse(frappe.db.exists("Subscription", {"party": self.customer}))

	def test_accepting_twice_is_refused(self):
		quotation = make_once_off_quote(self.customer)
		self.accept(quotation)
		frappe.set_user("Administrator")
		with self.assertRaises(quote_accept.QuoteNotAcceptable):
			self.accept(quotation)

	def test_an_unknown_line_a_blank_name_and_changed_terms_are_refused(self):
		quotation = make_once_off_quote(self.customer, optional_rates=[200])
		key = get_key(quotation.name)
		version = offers_version(quotation)
		frappe.set_user("Guest")
		cases = [
			(["not-a-line"], "Thandi", version),
			([quotation.items[0].name], "Thandi", version),
			([], " ", version),
			([], "Thandi", "old-version"),
		]
		for lines, name, terms in cases:
			with self.subTest(lines=lines, name=name), self.assertRaises(quote_accept.QuoteNotAcceptable):
				quote_accept.accept(quotation.name, key, name, lines, terms)


def offers_version(quotation) -> str:
	return quote_link.offers.get_terms_version(quotation.terms)


class TestAcceptPackage(FrappeTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")

	def test_a_package_quote_starts_the_subscription_and_sends_the_invite(self):
		customer, address = make_priced_property("quote-link-package@example.com", "35 Link Street")
		name = make_submitted_quote(address)
		quotation = frappe.get_doc("Quotation", name)
		key = get_key(name)
		version = offers_version(quotation)
		frappe.set_user("Guest")
		with patch("portal.services.quote_accept.invite_to_portal", return_value="Invited") as invite:
			result = quote_accept.accept(name, key, "Sipho Dlamini", [], version)
		frappe.set_user("Administrator")
		subscription = frappe.db.get_value("Quotation", name, "custom_subscription")
		self.assertTrue(subscription)
		self.assertEqual(frappe.db.get_value("Subscription", subscription, "party"), customer)
		self.assertEqual(result["next"], "invite")
		self.assertNotIn("deposit", result)
		invite.assert_called_once_with(customer)
		self.assertEqual(quote_link.get_shared_quote(name, key)["status"], "accepted")
