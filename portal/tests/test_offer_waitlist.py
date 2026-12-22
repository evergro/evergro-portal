"""A visitor outside every Route Zone joins the waitlist as a Lead with their property (spec 027, Phase 1)."""

import json
from unittest.mock import patch

import frappe
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request

from portal.api import promo as promo_api
from portal.patches import make_waitlist_lead_status
from portal.services import offers
from portal.tests.lead_notes import get_notes, remove_leads
from portal.tests.test_offer_api import DETAILS, OUTSIDE, PIN, SHAPES, OfferTestCase
from portal.tests.test_offers import make_campaign
from portal.tests.test_property_location import rectangle

FAR_SHAPES = [{"type": "grass", "path": rectangle(OUTSIDE["lat"], OUTSIDE["lng"], 20, 20)}]


class WaitlistCase(OfferTestCase):
	def setUp(self):
		super().setUp()
		remove_leads({"email_id": DETAILS["email"]})
		for address in frappe.get_all("Address", filters={"address_line1": DETAILS["address"]}, pluck="name"):
			frappe.delete_doc("Address", address, ignore_permissions=True, force=True)
		frappe.set_user("Guest")
		frappe.local.request_ip = "10.9.8.8"
		frappe.local.request = Request(EnvironBuilder(method="POST").get_environ())
		frappe.form_dict.cmd = "portal.api.promo.submit_offer_request"
		self.clear_rate_limit()

	def tearDown(self):
		frappe.set_user("Administrator")
		self.clear_rate_limit()
		frappe.local.request = None

	def clear_rate_limit(self):
		frappe.cache.delete(frappe.cache.make_key(f"rl:{frappe.form_dict.cmd}:{frappe.local.request_ip}"))

	def selection(self, **changes):
		return {"answers": {"goal": "green"}, "shapes": FAR_SHAPES, "pin": OUTSIDE, **changes}

	def submit(self, details=None, selection=None):
		return promo_api.submit_offer_request(self.slug, details or DETAILS, selection or self.selection())

	def get_lead(self):
		return frappe.get_doc("Lead", {"email_id": DETAILS["email"]})

	def get_addresses(self, lead):
		return frappe.get_all(
			"Dynamic Link",
			filters={"parenttype": "Address", "link_doctype": "Lead", "link_name": lead},
			pluck="parent",
		)


class TestWaitlistRequest(WaitlistCase):
	def test_an_unserved_pin_makes_a_waitlist_lead_with_its_property(self):
		self.assertEqual(self.submit(), {"outcome": "waitlist", "suburb": "Rosebank"})
		lead = self.get_lead()
		campaign = frappe.db.get_value("Campaign", {"custom_slug": self.slug})
		self.assertEqual((lead.status, lead.source), ("Waitlist", campaign))
		note = get_notes(lead.name)
		self.assertEqual(len(note), 1)
		self.assertIn("Outcome: waitlist", note[0])
		self.assertIn("Answers:", note[0])
		self.assertIn("lawn&apos;: 398", note[0])
		self.assertEqual(lead.campaign_name, frappe.db.get_value("Campaign", {"custom_slug": self.slug}))
		[name] = self.get_addresses(lead.name)
		address = frappe.get_doc("Address", name)
		self.assertEqual(
			(address.custom_latitude, address.custom_longitude), (OUTSIDE["lat"], OUTSIDE["lng"])
		)
		self.assertEqual(len(json.loads(address.custom_lawn_shapes)), 1)
		self.assertAlmostEqual(address.custom_lawn_area, 400, delta=10)
		self.assertEqual(
			(address.address_line2, address.city, address.pincode), ("Rosebank", "Johannesburg", "2196")
		)
		self.assertFalse(address.custom_route_zone)

	def test_the_same_visitor_again_updates_the_property_and_adds_a_note(self):
		self.submit()
		self.clear_rate_limit()
		moved = {"lat": OUTSIDE["lat"] + 0.001, "lng": OUTSIDE["lng"]}
		self.submit(selection=self.selection(pin=moved))
		lead = self.get_lead()
		self.assertEqual(frappe.db.count("Lead", {"email_id": DETAILS["email"]}), 1)
		self.assertEqual(len(get_notes(lead.name)), 2)
		[name] = self.get_addresses(lead.name)
		self.assertEqual(frappe.db.get_value("Address", name, "custom_latitude"), moved["lat"])

	def test_the_same_phone_with_a_new_email_is_the_same_lead(self):
		self.submit()
		self.clear_rate_limit()
		lead = self.get_lead()
		frappe.db.set_value("Lead", lead.name, "mobile_no", "+27825550188")
		self.submit(details={**DETAILS, "email": "nomsa-other@example.com"})
		self.assertEqual(frappe.db.count("Lead", {"mobile_no": ["like", "%825550188"]}), 1)
		self.assertEqual(len(get_notes(lead.name)), 2)
		remove_leads({"email_id": "nomsa-other@example.com"})

	def test_a_later_offer_keeps_the_first_campaign_of_a_waiting_lead(self):
		self.submit()
		self.clear_rate_limit()
		first = self.get_lead().campaign_name
		other = f"offer-api-{frappe.generate_hash(length=5)}"
		make_campaign(other)
		promo_api.submit_offer_request(other, DETAILS, self.selection())
		lead = self.get_lead()
		self.assertEqual(lead.campaign_name, first)
		self.assertEqual(len(get_notes(lead.name)), 2)
		self.assertIn(f"Offer: {other}", get_notes(lead.name)[1])

	def test_a_waiting_lead_with_a_pin_inside_a_zone_leaves_the_waitlist(self):
		self.submit()
		self.clear_rate_limit()
		self.assertEqual(self.get_lead().status, "Waitlist")
		self.submit(selection=self.selection(pin=PIN, shapes=SHAPES))
		self.assertEqual(self.get_lead().status, "Open")

	def test_another_street_adds_a_second_property(self):
		self.submit()
		self.submit(details={**DETAILS, "address": "9 Other Road"})
		self.assertEqual(len(self.get_addresses(self.get_lead().name)), 2)
		for address in frappe.get_all("Address", filters={"address_line1": "9 Other Road"}, pluck="name"):
			frappe.delete_doc("Address", address, ignore_permissions=True, force=True)

	def test_a_verified_drawing_is_not_changed_by_a_guest(self):
		self.submit()
		[name] = self.get_addresses(self.get_lead().name)
		frappe.db.set_value("Address", name, "custom_lawn_verified", 1)
		self.submit(selection=self.selection(pin={"lat": OUTSIDE["lat"] + 0.002, "lng": OUTSIDE["lng"]}))
		self.assertEqual(frappe.db.get_value("Address", name, "custom_latitude"), OUTSIDE["lat"])

	def test_a_lead_nobody_has_started_on_moves_to_the_waitlist(self):
		self.submit()
		frappe.db.set_value("Lead", self.get_lead().name, "status", "Lead")
		self.submit()
		self.assertEqual(self.get_lead().status, "Waitlist")

	def test_an_ongoing_lead_keeps_its_status(self):
		self.submit()
		frappe.db.set_value("Lead", self.get_lead().name, "status", "Replied")
		self.submit()
		self.assertEqual(self.get_lead().status, "Replied")

	def test_no_terms_are_needed_but_consent_is(self):
		campaign = frappe.get_doc("Campaign", frappe.db.get_value("Campaign", {"custom_slug": self.slug}))
		campaign.custom_terms = "<p>Terms</p>"
		campaign.save(ignore_permissions=True)
		with self.assertRaises(frappe.ValidationError):
			self.submit(details={**DETAILS, "consent": 0})
		self.assertEqual(self.submit()["outcome"], "waitlist")

	def test_a_served_pin_is_never_waitlisted_and_needs_the_terms(self):
		campaign = frappe.get_doc("Campaign", frappe.db.get_value("Campaign", {"custom_slug": self.slug}))
		campaign.custom_terms = "<p>Terms</p>"
		campaign.save(ignore_permissions=True)
		with self.assertRaises(frappe.ValidationError):
			self.submit(selection=self.selection(pin=PIN, shapes=SHAPES))
		version = offers.get_offer(self.slug)["termsVersion"]
		answer = self.submit(selection=self.selection(pin=PIN, shapes=SHAPES, terms_version=version))
		self.assertEqual(answer["outcome"], "priced")
		self.assertNotEqual(self.get_lead().status, "Waitlist")
		self.assertEqual(
			len(self.get_addresses(self.get_lead().name)), 1, "a priced request saves its property too"
		)

	@patch.dict(frappe.conf, {"google_maps_api_key": "test-key"})
	@patch("portal.services.front_image.frappe.enqueue")
	def test_a_lead_property_queues_no_front_image(self, enqueue):
		self.submit()
		self.assertFalse(
			[call for call in enqueue.call_args_list if "front_image" in str(call)], "no Street View call"
		)


class TestWaitlistStatus(WaitlistCase):
	def test_waitlist_is_a_status_a_lead_keeps_when_saved(self):
		self.submit()
		lead = self.get_lead()
		lead.save(ignore_permissions=True)
		self.assertEqual(frappe.db.get_value("Lead", lead.name, "status"), "Waitlist")
		self.assertIn("Waitlist", frappe.get_meta("Lead").get_field("status").options.split("\n"))

	def test_the_old_crm_status_patch_changes_nothing(self):
		frappe.set_user("Administrator")
		before = frappe.db.count("Lead")
		make_waitlist_lead_status.execute()
		self.assertEqual(frappe.db.count("Lead"), before)
