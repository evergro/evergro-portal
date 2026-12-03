"""Spec 041: the owner's review fixes of 2026-12-03 that live on the server."""

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.patches import remove_dog_access_answer, save_notification_defaults, set_call_out_minimum_100
from portal.services import notifications, offer_questions
from portal.tests.test_offers import make_campaign
from portal.tests.test_property_location import rectangle

DOG = {
	"question_key": "access",
	"question": "How will our team get in?",
	"answer_key": "yarddog",
	"answer_label": "There's a dog in the yard",
	"answer_reply": "We'll keep the gate shut behind us.",
	"effect": "Nothing",
}


def get_answers(campaign: str) -> list[str]:
	return frappe.get_all(
		"Campaign Question",
		filters={"parent": campaign, "question_key": "access"},
		order_by="idx",
		pluck="answer_key",
	)


class TestDogAnswer(FrappeTestCase):
	def test_the_seed_no_longer_offers_the_dog_answer(self):
		labels = [row["answer_label"] for row in offer_questions.get_rows()]
		self.assertNotIn("There's a dog in the yard", labels)

	def test_the_patch_removes_the_seeded_answer_and_is_safe_twice(self):
		campaign = make_campaign("dog-seeded", custom_questions=[*offer_questions.get_rows(), DOG])
		remove_dog_access_answer.execute()
		remove_dog_access_answer.execute()
		self.assertEqual(get_answers(campaign.name), ["open", "code", "home"])

	def test_an_access_question_staff_edited_keeps_the_answer(self):
		staff_answer = {**DOG, "answer_key": "buzzer", "answer_label": "Press the buzzer"}
		campaign = make_campaign(
			"dog-edited", custom_questions=[*offer_questions.get_rows(), DOG, staff_answer]
		)
		remove_dog_access_answer.execute()
		self.assertIn("yarddog", get_answers(campaign.name))


class TestCallOutMinimum(FrappeTestCase):
	def set_minimums(self, weekly, fortnightly):
		frappe.db.set_single_value(set_call_out_minimum_100.SETTINGS, "weekly_minimum_per_visit", weekly)
		frappe.db.set_single_value(
			set_call_out_minimum_100.SETTINGS, "fortnightly_minimum_per_visit", fortnightly
		)

	def get_minimums(self):
		get = frappe.db.get_single_value
		return (
			get(set_call_out_minimum_100.SETTINGS, "weekly_minimum_per_visit"),
			get(set_call_out_minimum_100.SETTINGS, "fortnightly_minimum_per_visit"),
		)

	def test_the_old_seeded_minimum_becomes_r100_twice_safely(self):
		self.set_minimums(250, 250)
		campaign = make_campaign(
			"callout-terms", custom_terms="<p>The minimum call-out is R250 a visit. Thanks.</p>"
		)
		set_call_out_minimum_100.execute()
		set_call_out_minimum_100.execute()
		self.assertEqual(self.get_minimums(), (100, 100))
		terms = frappe.db.get_value("Campaign", campaign.name, "custom_terms")
		self.assertEqual(terms, "<p>The minimum call-out is R100 a visit. Thanks.</p>")

	def test_a_minimum_staff_set_stays(self):
		self.set_minimums(180, 250)
		set_call_out_minimum_100.execute()
		self.assertEqual(self.get_minimums(), (180, 100))


class TestNotificationDefaults(FrappeTestCase):
	"""Spec 041 Decision 6: what the screen shows is what is stored, and the senders answer as before."""

	def make_customer(self, name):
		group = frappe.db.get_value("Customer Group", {"is_group": 0})
		doc = {
			"doctype": "Customer",
			"customer_name": name,
			"customer_type": "Individual",
			"customer_group": group,
		}
		return frappe.get_doc(doc).insert(ignore_permissions=True)

	def get_answers(self, customer):
		return {
			(channel, kind): notifications.is_message_allowed(customer, channel, kind)
			for channel in ("Email", "WhatsApp", "Push")
			for kind in notifications.DEFAULTS
		}

	def test_a_new_customer_has_the_defaults_saved_and_the_senders_answer_the_same(self):
		customer = self.make_customer("Notify Defaults New")
		rows = frappe.get_all(notifications.DOCTYPE, filters={"customer": customer.name}, pluck="channel")
		self.assertEqual(sorted(rows), ["Email", "WhatsApp"])
		frappe.db.delete(notifications.DOCTYPE, {"customer": customer.name})
		before = self.get_answers(customer.name)
		notifications.save_defaults(customer.name)
		self.assertEqual(self.get_answers(customer.name), before)

	def test_the_patch_fills_a_customer_with_no_rows_and_keeps_saved_choices(self):
		bare = self.make_customer("Notify Defaults Bare")
		chosen = self.make_customer("Notify Defaults Chosen")
		frappe.db.delete(notifications.DOCTYPE, {"customer": ["in", [bare.name, chosen.name]]})
		notifications.save_settings(chosen.name, "email", {"promotions": True})
		save_notification_defaults.execute()
		save_notification_defaults.execute()
		self.assertEqual(frappe.db.count(notifications.DOCTYPE, {"customer": bare.name}), 2)
		self.assertTrue(notifications.get_settings(chosen.name, "email")["promotions"])


def make_crm_lead(email: str) -> str:
	return (
		frappe.get_doc(
			{"doctype": "CRM Lead", "first_name": "Thandi", "last_name": "Service", "email": email}
		)
		.insert(ignore_permissions=True)
		.name
	)


def get_customer_addresses(customer: str) -> list[dict]:
	names = frappe.get_all(
		"Dynamic Link",
		filters={"parenttype": "Address", "link_doctype": "Customer", "link_name": customer},
		pluck="parent",
	)
	return frappe.get_all(
		"Address", filters={"name": ["in", names]}, fields=["address_type", "is_primary_address"]
	)


class TestServiceAddress(FrappeTestCase):
	"""Spec 041 Decision 7: one Service address per new customer, also where invoices go; no Billing copy."""

	def setUp(self):
		self.friend = {
			"address": "41 Service Road",
			"suburb": "Northcliff",
			"city": "Johannesburg",
			"postal_code": "2195",
		}
		shapes = [{"type": "grass", "path": rectangle(-26.1, 28.0, 20, 20)}]
		self.selection = {"pin": {"lat": -26.1, "lng": 28.0}, "shapes": shapes}

	def test_the_offer_makes_one_service_address_that_is_preferred_for_billing(self):
		from portal.services import lead_customer, offer_property

		lead = make_crm_lead("service-one@example.com")
		name = offer_property.save_property(lead, self.friend, self.selection)
		customer = lead_customer.make_customer_from_lead(
			frappe.get_doc("Address", name), ignore_permissions=True
		)
		self.assertEqual(
			get_customer_addresses(customer), [{"address_type": "Service", "is_primary_address": 1}]
		)

	def test_a_second_garden_of_the_same_lead_is_not_preferred(self):
		from portal.services import offer_property

		lead = make_crm_lead("service-two@example.com")
		offer_property.save_property(lead, self.friend, self.selection)
		second = offer_property.save_property(
			lead, {**self.friend, "address": "43 Service Road"}, self.selection
		)
		self.assertEqual(frappe.db.get_value("Address", second, "is_primary_address"), 0)

	def test_making_the_customer_turns_an_older_other_address_into_service(self):
		from portal.services import lead_customer

		lead = make_crm_lead("service-older@example.com")
		address = frappe.get_doc(
			{
				"doctype": "Address",
				"address_title": "45 Service Road",
				"address_type": "Other",
				"address_line1": "45 Service Road",
				"city": "Johannesburg",
				"country": "South Africa",
				"links": [{"link_doctype": "CRM Lead", "link_name": lead}],
			}
		).insert(ignore_permissions=True)
		customer = lead_customer.make_customer_from_lead(address, ignore_permissions=True)
		self.assertEqual(
			get_customer_addresses(customer), [{"address_type": "Service", "is_primary_address": 1}]
		)

	def test_the_patch_moves_offer_gardens_to_service_and_never_billing(self):
		from portal.patches import move_service_addresses_to_service_type

		lead = make_crm_lead("service-patch@example.com")
		made = {}
		for kind in ("Other", "Billing"):
			made[kind] = (
				frappe.get_doc(
					{
						"doctype": "Address",
						"address_title": f"47 {kind} Road",
						"address_type": kind,
						"address_line1": f"47 {kind} Road",
						"city": "Johannesburg",
						"country": "South Africa",
						"links": [{"link_doctype": "CRM Lead", "link_name": lead}],
					}
				)
				.insert(ignore_permissions=True)
				.name
			)
		move_service_addresses_to_service_type.execute()
		move_service_addresses_to_service_type.execute()
		self.assertEqual(frappe.db.get_value("Address", made["Other"], "address_type"), "Service")
		self.assertEqual(frappe.db.get_value("Address", made["Billing"], "address_type"), "Billing")
