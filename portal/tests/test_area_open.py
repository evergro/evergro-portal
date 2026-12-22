"""Area-open messages and the resume link (spec 061, Phase 4)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, now_datetime

from portal.api import promo as promo_api
from portal.api import staff as staff_api
from portal.services import area_open, offer_property, resume_link
from portal.tests.lead_notes import remove_leads
from portal.tests.test_offer_pricing import use_notes_rates
from portal.tests.test_route_zones import SQUARE, make_zone
from portal.tests.test_waitlist_report import make_waiting
from portal.tests.utils import make_customer_with_login
from portal.tests.whatsapp_utils import allow_marketing

SETTINGS = "Evergro Portal Settings"
INSIDE = {"lat": -26.205, "lng": 28.005}
OUTSIDE = {"lat": -26.5, "lng": 28.5}
SUBJECT = ("like", "Evergro Landscapers: we now cut lawns in %")


def get_told(lead: str) -> list[str]:
	return frappe.get_all(
		"Communication",
		filters={"reference_doctype": "Lead", "reference_name": lead, "subject": SUBJECT},
		pluck="content",
	)


def get_dry_runs(lead: str) -> list[str]:
	return frappe.get_all(
		"Notification Log",
		filters={"document_type": "Lead", "document_name": lead, "type": "Area Opened"},
		pluck="custom_whatsapp_text",
	)


class AreaOpenCase(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		allow_marketing(self)
		use_notes_rates()
		frappe.db.delete("Route Zone")
		remove_leads({"email_id": ["like", "wait-%@example.com"]})
		self.lead = make_waiting("Wait Inside", "8201", INSIDE)
		frappe.db.set_value("Lead", self.lead, "mobile_no", "0821234500")
		self.outside = make_waiting("Wait Outside", "8202", OUTSIDE)
		self.zone = make_zone("Area open square", SQUARE)


class TestResumeLink(AreaOpenCase):
	def test_the_link_gives_the_person_and_the_property_back(self):
		token = resume_link.make_token(self.lead)
		prefill = resume_link.get_prefill(token)
		self.assertEqual(prefill["name"], "Wait Inside")
		self.assertEqual(prefill["email"], "wait-inside@example.com")
		self.assertEqual(prefill["phone"], "0821234500")
		self.assertEqual(prefill["street"], "Wait Inside Street")
		self.assertEqual(prefill["pin"], INSIDE)
		self.assertEqual(len(prefill["shapes"]), 1)

	def test_only_a_hash_is_stored(self):
		token = resume_link.make_token(self.lead)
		stored = frappe.get_all(
			"Comment", filters={"reference_name": self.lead, "subject": resume_link.SUBJECT}, pluck="content"
		)
		self.assertEqual(stored, [resume_link.get_hash(token)])
		self.assertNotIn(token, stored[0])

	def test_a_wrong_or_tampered_token_gives_the_one_answer(self):
		token = resume_link.make_token(self.lead)
		tampered = token[:-1] + ("A" if token[-1] != "A" else "B")
		for bad in (tampered, "x" * 43, "", None, 5, "a" * 500):
			with self.assertRaises(resume_link.InvalidResumeLink) as caught:
				resume_link.get_prefill(bad)
			self.assertIn("expired or was already used", str(caught.exception))

	def test_an_old_link_expires_after_thirty_days(self):
		token = resume_link.make_token(self.lead)
		old = add_days(now_datetime(), -31)
		frappe.db.set_value(
			"Comment", {"reference_name": self.lead, "subject": resume_link.SUBJECT}, "creation", old
		)
		with self.assertRaises(resume_link.InvalidResumeLink):
			resume_link.get_prefill(token)
		frappe.db.set_value(
			"Comment",
			{"reference_name": self.lead, "subject": resume_link.SUBJECT},
			"creation",
			add_days(now_datetime(), -(resume_link.RESUME_LINK_DAYS - 1)),
		)
		self.assertEqual(resume_link.get_prefill(token)["name"], "Wait Inside")

	def test_it_stops_working_once_the_person_has_signed_up(self):
		token = resume_link.make_token(self.lead)
		frappe.db.set_value("Lead", self.lead, "status", "Converted")
		with self.assertRaises(resume_link.InvalidResumeLink):
			resume_link.get_prefill(token)

	def test_a_new_link_replaces_the_old_one(self):
		first = resume_link.make_token(self.lead)
		second = resume_link.make_token(self.lead)
		self.assertEqual(resume_link.get_lead(second), self.lead)
		with self.assertRaises(resume_link.InvalidResumeLink):
			resume_link.get_lead(first)

	def test_a_guest_can_use_it_and_gets_no_other_person(self):
		token = resume_link.make_token(self.lead)
		frappe.set_user("Guest")
		frappe.local.request_ip = "10.7.7.7"
		prefill = promo_api.resume_offer(token)
		self.assertEqual(prefill["email"], "wait-inside@example.com")
		self.assertNotIn("wait-outside@example.com", str(prefill))


class TestAreaOpenBatch(AreaOpenCase):
	def test_saving_the_zone_and_the_preview_send_nothing(self):
		rows = staff_api.get_area_open_preview(self.zone)
		self.assertEqual([row["lead"] for row in rows], [self.lead])
		self.assertEqual(rows[0]["channels"], ["Email", "WhatsApp"])
		self.assertFalse(rows[0]["isDone"])
		self.assertEqual(get_told(self.lead), [])
		self.assertFalse(
			frappe.db.exists("Comment", {"reference_name": self.lead, "subject": resume_link.SUBJECT})
		)

	def test_approve_sends_email_and_whatsapp_with_a_working_link_once(self):
		result = staff_api.send_area_open_messages(self.zone, [self.lead])
		self.assertEqual(result, {"sent": 1, "skipped": 0})
		(content,) = get_told(self.lead)
		self.assertIn("/offer/standard", content)
		self.assertNotIn("resume=", content)
		self.assertEqual(len(get_dry_runs(self.lead)), 1)
		self.assertTrue(
			frappe.db.exists("Comment", {"reference_name": self.lead, "subject": resume_link.SUBJECT})
		)
		again = staff_api.send_area_open_messages(self.zone, [self.lead])
		self.assertEqual(again["sent"], 0)
		self.assertEqual(len(get_told(self.lead)), 1)
		self.assertTrue(staff_api.get_area_open_preview(self.zone)[0]["isDone"])

	def test_a_person_with_two_leads_is_told_once(self):
		twin = make_waiting("Wait Twin", "8203", INSIDE)
		frappe.db.set_value("Lead", twin, "mobile_no", "+27821234500")
		rows = staff_api.get_area_open_preview(self.zone)
		self.assertEqual(len(rows), 1)
		staff_api.send_area_open_messages(self.zone, [row["lead"] for row in rows])
		self.assertEqual(len(get_told(self.lead)) + len(get_told(twin)), 1)
		self.assertTrue(area_open.has_been_told(twin, self.zone))
		self.assertTrue(area_open.has_been_told(self.lead, self.zone))

	def test_the_queued_mail_is_marked_for_redaction(self):
		staff_api.send_area_open_messages(self.zone, [self.lead])
		communication = frappe.db.get_value(
			"Communication", {"reference_name": self.lead, "subject": SUBJECT}
		)
		self.assertEqual(
			frappe.db.get_value("Email Queue", {"communication": communication}, "redact_message_after_send"),
			1,
		)

	def test_a_lead_outside_the_zone_is_never_sent_to(self):
		result = staff_api.send_area_open_messages(self.zone, [self.outside, "NO-SUCH-LEAD"])
		self.assertEqual(result, {"sent": 0, "skipped": 2})
		self.assertEqual(get_told(self.outside), [])

	def test_approving_closes_the_zones_todo(self):
		todo = frappe.get_doc(
			{
				"doctype": "ToDo",
				"allocated_to": "Administrator",
				"reference_type": "Route Zone",
				"reference_name": self.zone,
				"description": "x",
			}
		).insert(ignore_permissions=True)
		staff_api.send_area_open_messages(self.zone, [self.lead])
		self.assertEqual(frappe.db.get_value("ToDo", todo.name, "status"), "Closed")

	def test_a_customer_and_a_guest_are_refused(self):
		email = "area-open-customer@example.com"
		make_customer_with_login(email, "Area Open Customer")
		for user in (email, "Guest"):
			frappe.set_user(user)
			with self.assertRaises(frappe.PermissionError):
				staff_api.get_area_open_preview(self.zone)
			with self.assertRaises(frappe.PermissionError):
				staff_api.send_area_open_messages(self.zone, [self.lead])

	def test_an_inactive_zone_has_nobody_to_tell(self):
		frappe.db.set_value("Route Zone", self.zone, "is_active", 0)
		self.assertEqual(area_open.get_preview(self.zone), [])
