"""After staff verify a sign-up's drawing, the terms patch and the guest limits (spec 029 Phase 4)."""

import json

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.api import promo as promo_api
from portal.patches import fix_offer_terms_billing_day
from portal.services import offer_catalogue, offer_quote
from portal.tests.test_offer_sign_up import EMAIL, PHONE, SignUpCase
from portal.tests.test_property_location import rectangle

AGENT = "Administrator"


class TestVerifiedPrice(SignUpCase):
	def setUp(self):
		super().setUp()
		frappe.db.set_single_value("Evergro Portal Settings", "quote_follow_up_agent", AGENT)
		self.result = self.sign_up()
		frappe.set_user("Administrator")
		self.address = frappe.db.get_value(
			"Subscription", self.result["subscription"], "custom_service_address"
		)

	def verify(self, north: float = 0, east: float = 0):
		address = frappe.get_doc("Address", self.address)
		if north:
			address.custom_lawn_shapes = json.dumps(
				[{"type": "grass", "path": rectangle(-26.205, 28.005, north, east)}]
			)
			address.save()
		address.custom_lawn_verified = 1
		address.save()

	def todos(self) -> list[str]:
		return frappe.get_all(
			"ToDo",
			filters={"reference_name": self.result["subscription"], "description": ["like", "Phone %"]},
			pluck="description",
		)

	def test_a_verified_drawing_within_ten_percent_changes_nothing(self):
		self.verify(28, 26)
		self.assertEqual(self.todos(), [])

	def test_a_bigger_verified_lawn_asks_the_agent_to_phone_with_both_prices(self):
		self.verify(34, 34)
		todos = self.todos()
		self.assertEqual(len(todos), 1)
		self.assertIn(f"signed up at R{self.result['perMonth']:,.2f}", todos[0])
		self.assertIn("verified price R", todos[0])

	def test_a_verified_lawn_we_cannot_price_asks_for_a_quote(self):
		self.verify(45, 45)
		self.assertIn("quote by hand", self.todos()[0])


class TestTermsPatch(SignUpCase):
	def test_only_the_seeded_text_changes_and_twice_is_safe(self):
		frappe.set_user("Administrator")
		seeded = offer_catalogue.SEEDED_SPRING_TERMS.strip()
		old = seeded.replace(offer_catalogue.DUE_SENTENCE, offer_catalogue.OLD_DUE_SENTENCE)
		campaign = frappe.db.get_value("Campaign", {"custom_slug": self.slug})
		frappe.db.set_value("Campaign", campaign, "custom_terms", old)
		edited = frappe.db.get_value("Campaign", {"campaign_name": "Spring special"})
		if edited:
			frappe.db.set_value("Campaign", edited, "custom_terms", old + "<p>Our own line.</p>")
		fix_offer_terms_billing_day.execute()
		fix_offer_terms_billing_day.execute()
		self.assertEqual(frappe.db.get_value("Campaign", campaign, "custom_terms"), seeded)
		self.assertNotIn("1st of the month", seeded)
		if edited:
			self.assertIn("1st of the month", frappe.db.get_value("Campaign", edited, "custom_terms"))


class TestGuestLimits(SignUpCase):
	def test_an_over_long_slug_or_name_gets_a_plain_message(self):
		with self.assertRaises(offer_quote.InvalidOfferRequest) as caught:
			promo_api.get_offer("x" * 500)
		self.assertEqual(str(caught.exception), "This offer has ended.")
		with self.assertRaises(frappe.ValidationError) as caught:
			self.sign_up(details=self.details(name="N" * 500))
		self.assertEqual(str(caught.exception), "Please tell us your name.")

	def test_nothing_personal_is_in_the_error_log(self):
		start = frappe.utils.now_datetime()
		for bad in ({"password": "abc"}, {"email": "not-an-email"}):
			with self.assertRaises(frappe.ValidationError):
				self.sign_up(details=self.details(**bad))
		self.sign_up()
		frappe.set_user("Administrator")
		# ERPNext's own telephony log (a stale Call Log on the test site) is not the portal's and is left out
		logs = frappe.get_all("Error Log", filters={"creation": [">=", start]}, pluck="error")
		for error in logs:
			if "erpnext/telephony" not in error:
				self.assertNotIn(EMAIL, error)
				self.assertNotIn(PHONE, error)


class TestApprovedServiceTerms(FrappeTestCase):
	"""The owner's clauses of 2026-12-04 (spec 045): seeded terms get them, edited terms stay."""

	def test_seeded_terms_get_the_clauses_once_and_edited_ones_stay(self):
		from portal.patches import add_approved_service_terms
		from portal.services import referral_signup

		names = []
		for letter in "ABC":
			title = f"Spec 045 terms {letter}"
			if not frappe.db.exists("Campaign", {"campaign_name": title}):
				frappe.get_doc(
					{"doctype": "Campaign", "campaign_name": title, "naming_series": "SAL-CAM-.YYYY.-"}
				).insert(ignore_permissions=True)
			names.append(frappe.db.get_value("Campaign", {"campaign_name": title}))
		old = [
			offer_catalogue.SEEDED_STANDARD_TERMS.strip(),
			referral_signup.get_referral_terms(is_seeded_text=True),
			offer_catalogue.SEEDED_STANDARD_TERMS.strip() + "<p>Our own line.</p>",
		]
		for name, terms in zip(names, old, strict=False):
			frappe.db.set_value("Campaign", name, "custom_terms", terms)
		add_approved_service_terms.execute()
		add_approved_service_terms.execute()
		after = [frappe.db.get_value("Campaign", name, "custom_terms") for name in names]
		self.assertEqual(after[0], offer_catalogue.STANDARD_TERMS)
		self.assertEqual(after[1], referral_signup.get_referral_terms())
		self.assertEqual(after[2], old[2])
		self.assertEqual(after[0].count("<h3>Your service</h3>"), 1)
		self.assertNotIn("one week's notice", after[0])
		self.assertIn("<strong>Moving a visit.</strong> You can ask in the portal", after[1])

	def test_the_offer_email_names_the_summer_special_and_the_notice(self):

		with open(frappe.get_app_path("portal", "fixtures", "email_template.json")) as file:
			html = next(row for row in json.load(file) if row["name"] == "Evergro Campaign Offer")[
				"response_html"
			]
		self.assertIn("Cancel with 4 weeks' written notice.", html)
		self.assertIn("Summer special", html)
		self.assertIn("/offer/a4373a31ca1e9782c02a7ca8be01d822e9320963", html)
		self.assertNotIn("No contract", html)
