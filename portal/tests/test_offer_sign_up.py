"""A guest with a price signs up from an offer: every record in one call, or none (spec 029 Phase 1)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate, nowdate
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request

from portal.api import promo as promo_api
from portal.services import customer_defaults, offer_sign_up, offer_subscription, offers, route_zones
from portal.tests.lead_notes import remove_leads
from portal.tests.test_offer_api import DETAILS, OUTSIDE, PIN, SHAPES, OfferTestCase
from portal.tests.utils import get_type_keys

PASSWORD = "Green lawns 4 every Tuesday!"
EMAIL = "sign-up-guest@example.com"
PHONE = "0825550199"


def remove_person(email: str, phone: str) -> None:
	"""The dev site keeps what a hand check made; each test starts without this person."""
	for doctype, field in (("User", "name"), ("Has Role", "parent"), ("Portal User", "user")):
		frappe.db.delete(doctype, {field: email})
	for field, value in (("email_id", email), ("mobile_no", phone)):
		remove_leads({field: value})
	contacts = frappe.get_all("Contact Email", {"email_id": email}, pluck="parent")
	contacts += frappe.get_all("Contact Phone", {"phone": phone}, pluck="parent")
	for doctype, field in (
		("Contact", "name"),
		("Contact Email", "parent"),
		("Contact Phone", "parent"),
		("Dynamic Link", "parent"),
	):
		frappe.db.delete(doctype, {field: ["in", contacts or [""]]})


class SignUpCase(OfferTestCase):
	def setUp(self):
		super().setUp()
		offer_subscription.seed_plans()
		# The test runner resets the install value, and ERPNext's Lead to Customer reads it (spec 062 Decision 8)
		customer_defaults.fill_default_customer_group()
		frappe.db.set_single_value("Evergro Portal Settings", "first_visit_lead_days", 2)
		remove_person(EMAIL, PHONE)
		frappe.set_user("Guest")

	def tearDown(self):
		frappe.set_user("Administrator")

	def details(self, **changes):
		return {**DETAILS, "email": EMAIL, "phone": PHONE, "password": PASSWORD, **changes}

	def selection(self, **changes):
		return {
			"answers": {"goal": "green"},
			"shapes": SHAPES,
			"pin": PIN,
			"package": "PKG-PREMIUM",
			"frequency": "Weekly",
			"add_ons": ["SRV-POOP-SCOOP-ADDON"],
			"terms_version": offers.get_offer(self.slug)["termsVersion"],
			**changes,
		}

	def sign_up(self, details=None, selection=None):
		return offer_sign_up.start_subscription(
			self.slug, details or self.details(), selection or self.selection()
		)

	def count_records(self) -> tuple:
		return (
			frappe.db.count("User", {"name": EMAIL}),
			frappe.db.count("Lead", {"email_id": EMAIL}),
			frappe.db.count("Contact Email", {"email_id": EMAIL}),
		)


class TestSignUp(SignUpCase):
	def test_one_of_each_record_with_the_right_links(self):
		result = self.sign_up()
		customer = frappe.get_doc("Customer", result["customer"])
		# Named by the owner's code (spec 022); an earlier test's customer takes the first digits
		self.assertRegex(customer.name, r"^NG\d{4}JO$")
		self.assertEqual((customer.customer_group, customer.customer_type), ("Residential", "Individual"))
		self.assertEqual([row.user for row in customer.portal_users], [EMAIL])
		user = frappe.get_doc("User", EMAIL)
		self.assertEqual(user.user_type, "Website User")
		self.assertIn("Customer", frappe.get_roles(EMAIL))
		contact = frappe.get_doc("Contact", customer.customer_primary_contact)
		self.assertEqual((contact.user, contact.email_id), (EMAIL, EMAIL))
		subscription = frappe.get_doc("Subscription", result["subscription"])
		address = frappe.get_doc("Address", subscription.custom_service_address)
		self.assertEqual(
			{
				(link.link_doctype, link.link_name)
				for link in address.links
				if link.link_doctype == "Customer"
			},
			{("Customer", customer.name)},
		)
		lead = frappe.get_doc("Lead", {"email_id": EMAIL})
		self.assertEqual(lead.status, "Converted")
		self.assertEqual(frappe.db.get_value("Customer", {"lead_name": lead.name}), customer.name)
		self.assertEqual(self.count_records(), (1, 1, 1))

	def test_the_subscription_costs_what_the_plan_step_showed(self):
		quote = offer_sign_up.offer_quote.get_selection_quote(self.slug, self.selection())
		premium = next(row for row in quote["packages"] if row["id"] == "PKG-PREMIUM")
		add_on = next(row for row in quote["addOns"] if row["id"] == "SRV-POOP-SCOOP-ADDON")
		result = self.sign_up()
		self.assertAlmostEqual(result["perMonth"], premium["perMonth"] + add_on["perMonth"])
		frappe.set_user("Administrator")
		subscription = frappe.get_doc("Subscription", result["subscription"])
		subscription.current_invoice_start = subscription.start_date
		items = subscription.get_items_from_plans(subscription.plans)
		self.assertAlmostEqual(sum(item["qty"] * item["rate"] for item in items), result["perMonth"])

	def test_the_start_is_a_zone_day_after_the_lead_days_and_sets_the_billing_day(self):
		result = self.sign_up()
		start = getdate(result["firstVisit"])
		self.assertEqual(start.strftime("%A"), "Tuesday")
		self.assertGreaterEqual(start, getdate(add_days(nowdate(), 2)))
		self.assertEqual(start, route_zones.get_next_open_day("Offer zone", after=add_days(nowdate(), 1)))
		day = start.day if start.day <= 28 else 31
		self.assertEqual(frappe.db.get_value("Customer", result["customer"], "custom_billing_day"), str(day))

	def test_a_later_open_day_may_be_chosen_but_not_any_day(self):
		days = offer_sign_up.get_open_days(self.slug, PIN)
		self.assertEqual(len(days), 5)
		with self.assertRaises(offer_sign_up.SignUpRefused):
			self.sign_up(selection=self.selection(start_date=str(add_days(days[0]["date"], 1))))
		result = self.sign_up(selection=self.selection(start_date=days[2]["date"]))
		self.assertEqual(result["firstVisit"], days[2]["date"])

	def test_the_birthday_is_kept_on_the_user_only(self):
		self.sign_up(details=self.details(birthday="1990-07-23"))
		self.assertEqual(str(frappe.db.get_value("User", EMAIL, "birth_date")), "1990-07-23")

	def test_the_terms_are_a_comment_on_the_customer(self):
		campaign = frappe.get_doc("Campaign", frappe.db.get_value("Campaign", {"custom_slug": self.slug}))
		campaign.custom_terms = "<p>Sign-up terms</p>"
		campaign.save(ignore_permissions=True)
		customer = self.sign_up()["customer"]
		comment = frappe.get_all(
			"Comment", {"reference_doctype": "Customer", "reference_name": customer}, pluck="content"
		)
		self.assertEqual(len(comment), 1)
		self.assertIn("Sign-up terms", comment[0])
		self.assertIn("Terms accepted", comment[0])

	def test_an_existing_lead_is_converted_not_doubled(self):
		frappe.set_user("Administrator")
		frappe.get_doc(
			{"doctype": "Lead", "first_name": "Nomsa", "last_name": "Guest", "mobile_no": PHONE}
		).insert()
		frappe.set_user("Guest")
		self.sign_up()
		leads = frappe.get_all("Lead", {"mobile_no": PHONE}, ["status"])
		self.assertEqual([lead.status for lead in leads], ["Converted"])


class TestSignUpRefused(SignUpCase):
	def test_an_error_after_the_user_leaves_nothing_behind(self):
		with patch.object(
			offer_subscription, "make_subscription", side_effect=frappe.ValidationError("boom")
		):
			with self.assertRaises(frappe.ValidationError):
				self.sign_up()
		self.assertEqual(self.count_records(), (0, 0, 0))

	def test_a_known_email_gets_one_neutral_message_and_nothing_is_made(self):
		self.sign_up()
		frappe.set_user("Guest")
		with self.assertRaises(offer_sign_up.SignUpRefused) as caught:
			self.sign_up(details=self.details(phone="0825550111"))
		self.assertEqual(str(caught.exception), offer_sign_up.NOT_NEW)
		self.assertEqual(self.count_records(), (1, 1, 1))

	def test_a_customers_phone_with_a_new_email_is_refused(self):
		self.sign_up()
		frappe.set_user("Guest")
		remove_person("stranger@example.com", "0825550111")
		with self.assertRaises(offer_sign_up.SignUpRefused) as caught:
			self.sign_up(details=self.details(email="stranger@example.com"))
		self.assertEqual(str(caught.exception), offer_sign_up.NOT_NEW)
		self.assertFalse(frappe.db.exists("User", "stranger@example.com"))

	def test_a_weak_password_is_refused(self):
		with self.assertRaises(frappe.ValidationError):
			self.sign_up(details=self.details(password="abc"))
		self.assertEqual(self.count_records(), (0, 0, 0))

	def test_a_pin_outside_the_zones_is_refused(self):
		with self.assertRaises(offer_sign_up.SignUpRefused):
			self.sign_up(selection=self.selection(pin=OUTSIDE))

	def test_a_size_we_quote_by_hand_is_refused(self):
		frappe.db.delete("Item Price", {"item_code": "SVC-GREENCARE-LG"})
		with self.assertRaises(offer_sign_up.SignUpRefused):
			self.sign_up()
		self.assertEqual(self.count_records(), (0, 0, 0))

	def test_an_add_on_that_is_not_offered_is_refused(self):
		with self.assertRaises(offer_sign_up.SignUpRefused):
			self.sign_up(selection=self.selection(add_ons=["SVC-EDGE"]))

	def test_a_logged_in_person_is_refused(self):
		frappe.set_user("Administrator")
		with self.assertRaises(offer_sign_up.SignUpRefused):
			self.sign_up()


class TestSignUpApi(SignUpCase):
	def setUp(self):
		super().setUp()
		frappe.local.request_ip = "10.9.8.6"
		frappe.local.request = Request(EnvironBuilder(method="POST").get_environ())
		frappe.form_dict.cmd = "portal.api.promo.start_subscription"
		self.key = frappe.cache.make_key(f"rl:{frappe.form_dict.cmd}:{frappe.local.request_ip}")
		frappe.cache.delete(self.key)
		frappe.local.login_manager = type("Login", (), {"login_as": lambda self, user: None})()

	def tearDown(self):
		super().tearDown()
		del frappe.local.login_manager
		frappe.local.request = None
		frappe.cache.delete(self.key)

	def call(self):
		return promo_api.start_subscription(self.slug, self.details(), self.selection())

	def test_the_answer_sends_to_the_card_page_and_holds_no_private_detail(self):
		answer = self.call()
		self.assertEqual(answer["redirect"], "/portal/account/payments/card?first=1")
		self.assertEqual(sorted(answer), sorted(get_type_keys("OfferSignUp")))
		self.assertEqual((answer["payment"], answer["invoice"]), ("service_day", None))
		days = promo_api.get_open_days(self.slug, PIN["lat"], PIN["lng"])
		self.assertEqual(sorted(days[0]), sorted(get_type_keys("OpenDay")))
		self.assertNotIn("user", answer)
		self.assertNotIn(PASSWORD, frappe.as_json(answer))

	def test_the_fourth_call_in_five_minutes_is_refused(self):
		for _attempt in range(3):
			with self.assertRaises(frappe.ValidationError):
				promo_api.start_subscription(self.slug, self.details(password="abc"), self.selection())
		with self.assertRaises(frappe.exceptions.RateLimitExceededError):
			self.call()
