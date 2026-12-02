"""The guest methods of an offer: area check, quote and the request (spec 025, Phase 3)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request

from portal.api import promo as promo_api
from portal.services import lawn_shapes, offer_catalogue, offer_quote, offers
from portal.tests.test_offer_flow import make_question
from portal.tests.test_offer_pricing import use_notes_rates
from portal.tests.test_offers import make_campaign
from portal.tests.test_property_location import rectangle
from portal.tests.test_route_zones import SQUARE, make_zone

PIN = {"lat": -26.205, "lng": 28.005}
OUTSIDE = {"lat": -26.5, "lng": 28.5}
SHAPES = [
	{"type": "grass", "path": rectangle(-26.2050, 28.0050, 28, 25)},
	{"type": "paving", "path": rectangle(-26.2060, 28.0050, 15, 10)},
	{"type": "beds", "path": rectangle(-26.2070, 28.0050, 8, 10)},
]
DETAILS = {
	"name": "Nomsa Guest",
	"phone": "082 555 0188",
	"email": "nomsa-offer@example.com",
	"address": "4 Jacaranda Street",
	"suburb": "Rosebank",
	"city": "Johannesburg",
	"postal_code": "2196",
	"consent": 1,
}


class OfferTestCase(FrappeTestCase):
	def setUp(self):
		use_notes_rates()
		frappe.db.delete("Route Zone")
		make_zone("Offer zone", SQUARE)
		self.slug = f"offer-api-{frappe.generate_hash(length=5)}"
		make_campaign(
			self.slug,
			custom_questions=[
				make_question("goal", "green", "Suggest package", "PKG-PREMIUM"),
				make_question("goal", "tidy", "Suggest package", "PKG-ESSENTIAL"),
				make_question("frequency", "fortnightly", "Set frequency", "Fortnightly"),
				make_question("dog", "yes", "Add add-on", "SRV-POOP-SCOOP-ADDON"),
			],
			custom_deals=[
				{"deal_type": "Free first cut", "label": "First cut free"},
				{
					"deal_type": "Free add-on",
					"label": "GreenCare",
					"item": "SVC-GREENCARE-SM",
					"requires_answer": "goal:green",
				},
			],
		)

	def quote(self, answers, pin=PIN, shapes=SHAPES):
		return offer_quote.get_quote(self.slug, answers, shapes, pin)


class TestShapes(FrappeTestCase):
	def test_beds_are_a_shape_type_with_their_own_area(self):
		totals = lawn_shapes.get_totals(lawn_shapes.get_valid_shapes(SHAPES))
		self.assertAlmostEqual(totals["beds"], 80, delta=3)
		self.assertAlmostEqual(totals["grass"], 700, delta=15)


class TestQuote(OfferTestCase):
	def test_a_pin_in_a_zone_is_served_and_names_the_weekday(self):
		self.assertEqual(
			offer_quote.check_service_area(**{"latitude": PIN["lat"], "longitude": PIN["lng"]}),
			{"isServed": True, "weekday": "Tuesday"},
		)

	def test_a_pin_outside_every_zone_is_waitlisted_with_no_prices(self):
		quote = self.quote({}, pin=OUTSIDE)
		self.assertEqual((quote["outcome"], quote["packages"]), ("waitlist", []))

	def test_the_areas_come_from_the_shapes_and_the_packages_are_priced(self):
		quote = self.quote({"goal": "tidy"})
		self.assertEqual(quote["outcome"], "priced")
		self.assertEqual(
			[package["id"] for package in quote["packages"]], ["PKG-ESSENTIAL", "PKG-STANDARD", "PKG-PREMIUM"]
		)
		self.assertAlmostEqual(quote["packages"][0]["perVisit"], 435, delta=8)

	def test_the_fullest_suggested_package_is_recommended(self):
		self.assertEqual(self.quote({"goal": "green"})["recommendedId"], "PKG-PREMIUM")
		self.assertEqual(self.quote({"goal": "tidy"})["recommendedId"], "PKG-ESSENTIAL")
		self.assertEqual(self.quote({})["recommendedId"], "PKG-ESSENTIAL")

	def test_fortnightly_is_priced_for_two_visits_and_offers_weekly_as_an_upsell(self):
		quote = self.quote({"frequency": "fortnightly"})
		self.assertEqual((quote["frequency"], quote["packages"][0]["visitsPerMonth"]), ("Fortnightly", 2))
		self.assertIn("PKG-ESSENTIAL", quote["upsells"]["weeklyPerMonth"])
		self.assertEqual(self.quote({})["upsells"]["weeklyPerMonth"], {})

	def test_greencare_is_an_upsell_for_the_packages_without_it(self):
		upsells = self.quote({})["upsells"]
		self.assertEqual(upsells["greenCarePackages"], ["PKG-ESSENTIAL", "PKG-STANDARD"])
		self.assertEqual(upsells["greenCarePerMonth"], 540)

	def test_the_dog_answer_suggests_the_poop_scoop_with_its_monthly_price(self):
		add_ons = {row["id"]: row for row in self.quote({"dog": "yes"})["addOns"]}
		self.assertTrue(add_ons["SRV-POOP-SCOOP-ADDON"]["isSuggested"])
		self.assertEqual(add_ons["SRV-POOP-SCOOP-ADDON"]["perMonth"], 250)
		self.assertFalse(add_ons["SRV-POOL-SKIM-ADDON"]["isSuggested"])

	def test_a_deal_that_needs_an_answer_shows_only_with_it(self):
		self.assertEqual(
			[deal["label"] for deal in self.quote({"goal": "green"})["deals"]],
			["First cut free", "GreenCare"],
		)
		self.assertEqual(
			[deal["label"] for deal in self.quote({"goal": "tidy"})["deals"]], ["First cut free"]
		)

	def test_no_grass_or_a_bad_shape_is_refused(self):
		for shapes in ([SHAPES[1]], [{"type": "grass", "path": []}], "not json", []):
			with self.assertRaises(frappe.ValidationError):
				self.quote({}, shapes=shapes)

	def test_a_huge_lawn_is_refused(self):
		huge = [{"type": "grass", "path": rectangle(-26.2, 28.0, 3000, 3000)}]
		with self.assertRaises(frappe.ValidationError):
			self.quote({}, shapes=huge)

	def test_the_standard_flow_applies_no_deal_even_with_the_same_answers(self):
		offer_catalogue.seed_standard_prices()
		quote = offer_quote.get_quote("standard", {"goal": "green"}, SHAPES, PIN)
		self.assertEqual(quote["deals"], [])
		self.assertEqual(quote["outcome"], "priced")

	def test_an_ended_or_unknown_offer_is_refused(self):
		with self.assertRaises(frappe.ValidationError):
			offer_quote.get_quote("no-such-offer", {}, SHAPES, PIN)

	def test_answers_that_are_not_text_are_refused(self):
		for answers in ({"goal": ["x"]}, {1: "x"}, "[]", {str(n): "x" for n in range(30)}):
			with self.assertRaises(frappe.ValidationError):
				self.quote(answers)

	def test_an_outside_pin_shows_nothing_about_the_campaign_prices(self):
		self.assertNotIn("areas", self.quote({}, pin=OUTSIDE))


class TestRequest(OfferTestCase):
	def setUp(self):
		super().setUp()
		frappe.db.delete("CRM Lead", {"email": DETAILS["email"]})
		frappe.set_user("Guest")
		frappe.local.request_ip = "10.9.8.7"
		frappe.local.request = Request(EnvironBuilder(method="POST").get_environ())
		frappe.form_dict.cmd = "portal.api.promo.submit_offer_request"
		frappe.cache.delete(frappe.cache.make_key(f"rl:{frappe.form_dict.cmd}:{frappe.local.request_ip}"))

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.local.request = None
		frappe.cache.delete(frappe.cache.make_key(f"rl:{frappe.form_dict.cmd}:{frappe.local.request_ip}"))

	def test_a_campaign_with_terms_needs_the_current_version_accepted(self):
		campaign = frappe.get_doc("Campaign", frappe.db.get_value("Campaign", {"custom_slug": self.slug}))
		campaign.custom_terms = "<p>Terms one</p><script>alert(1)</script>"
		campaign.save(ignore_permissions=True)
		offer = offers.get_offer(self.slug)
		self.assertIn("Terms one", offer["terms"])
		self.assertNotIn("<script", offer["terms"])
		with self.assertRaises(frappe.ValidationError):
			self.submit()
		with self.assertRaises(frappe.ValidationError):
			self.submit(selection=self.selection(terms_version="stale"))
		self.submit(selection=self.selection(terms_version=offer["termsVersion"]))
		lead = frappe.db.get_value("CRM Lead", {"email": DETAILS["email"]})
		notes = frappe.get_all(
			"FCRM Note",
			filters={"reference_docname": lead, "title": ["like", "Terms accepted%"]},
			fields=["content"],
		)
		self.assertEqual(len(notes), 1)
		self.assertIn("Terms one", notes[0].content)
		campaign.custom_terms = "<p>Terms two</p>"
		campaign.save(ignore_permissions=True)
		self.assertNotEqual(offers.get_offer(self.slug)["termsVersion"], offer["termsVersion"])
		self.submit(selection=self.selection(terms_version=offers.get_offer(self.slug)["termsVersion"]))
		self.assertEqual(
			frappe.db.count("FCRM Note", {"reference_docname": lead, "title": ["like", "Terms accepted%"]}), 2
		)

	def test_city_and_a_four_digit_postal_code_are_required(self):
		for bad in ({"city": ""}, {"postal_code": ""}, {"postal_code": "21960"}, {"postal_code": "21a6"}):
			with self.assertRaises(frappe.ValidationError):
				self.submit(details={**DETAILS, **bad})
		self.submit()
		lead = frappe.db.get_value("CRM Lead", {"email": DETAILS["email"]})
		note = frappe.get_all(
			"FCRM Note", filters={"reference_docname": lead, "title": ["like", "Offer:%"]}, fields=["content"]
		)[0]
		self.assertIn("Johannesburg 2196", note.content)

	def selection(self, **changes):
		return {
			"answers": {"goal": "green"},
			"shapes": SHAPES,
			"pin": PIN,
			"package": "PKG-PREMIUM",
			"frequency": "Weekly",
			"add_ons": ["SRV-POOP-SCOOP-ADDON"],
			**changes,
		}

	def submit(self, details=None, selection=None):
		return promo_api.submit_offer_request(self.slug, details or DETAILS, selection or self.selection())

	def test_a_request_makes_a_lead_with_the_selection_in_a_note(self):
		self.assertEqual(self.submit()["outcome"], "priced")
		lead = frappe.get_doc("CRM Lead", {"email": DETAILS["email"]})
		self.assertEqual(lead.source, "Offer page")
		note = frappe.get_all("FCRM Note", filters={"reference_docname": lead.name}, fields=["content"])[
			0
		].content
		for text in ("Premium", "SRV-POOP-SCOOP-ADDON", "Consent given", "Rosebank"):
			self.assertIn(text, note)

	def test_only_the_birthday_month_is_kept(self):
		self.submit(details={**DETAILS, "birthday": "1990-07-23"})
		note = frappe.get_all(
			"FCRM Note",
			filters={"reference_docname": frappe.db.get_value("CRM Lead", {"email": DETAILS["email"]})},
			fields=["content"],
		)[0].content
		self.assertIn("Birthday month: July", note)
		self.assertNotIn("1990", note)

	def test_the_same_person_twice_adds_a_note_not_a_lead(self):
		self.submit()
		self.submit()
		self.assertEqual(frappe.db.count("CRM Lead", {"email": DETAILS["email"]}), 1)

	def test_without_consent_nothing_is_saved(self):
		with self.assertRaises(frappe.ValidationError):
			self.submit(details={**DETAILS, "consent": 0})
		self.assertEqual(frappe.db.count("CRM Lead", {"email": DETAILS["email"]}), 0)

	def test_a_pin_outside_the_zones_is_still_a_lead_on_the_waitlist(self):
		self.assertEqual(self.submit(selection=self.selection(pin=OUTSIDE))["outcome"], "waitlist")
		self.assertEqual(frappe.db.count("CRM Lead", {"email": DETAILS["email"]}), 1)

	def test_the_price_in_the_note_is_worked_out_on_the_server(self):
		self.submit(selection=self.selection(package="PKG-ESSENTIAL", perMonth=1))
		lead = frappe.get_doc("CRM Lead", {"email": DETAILS["email"]})
		note = frappe.get_all("FCRM Note", filters={"reference_docname": lead.name}, fields=["content"])[
			0
		].content
		self.assertNotIn("R1.00 a month", note)
		self.assertIn("R1,7", note)

	def test_the_sixth_request_in_an_hour_is_refused(self):
		for _attempt in range(5):
			self.submit()
		with self.assertRaises(frappe.exceptions.RateLimitExceededError):
			self.submit()
