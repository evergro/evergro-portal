import frappe
from frappe.tests.utils import FrappeTestCase
from werkzeug.test import EnvironBuilder
from werkzeug.wrappers import Request

from portal.api import referral as referral_api
from portal.services import referral_signup, referrals
from portal.tests.utils import make_customer_with_login

FRIEND = {
	"name": "Thabo Friend",
	"phone": "082 555 0142",
	"email": "thabo-friend@example.com",
	"address": "12 Acacia Road",
	"suburb": "Rosebank",
	"frequency": "Weekly",
}


class TestReferFriend(FrappeTestCase):
	def setUp(self):
		frappe.set_user("Guest")
		frappe.local.request_ip = "10.1.2.3"
		frappe.local.request = Request(EnvironBuilder(method="POST").get_environ())
		frappe.form_dict.cmd = "portal.api.referral.submit_referral"
		frappe.cache.delete(frappe.cache.make_key(f"rl:{frappe.form_dict.cmd}:{frappe.local.request_ip}"))
		self.referrer = make_customer_with_login("refer-friend-owner@example.com", "Lindiwe Referrer")
		self.code = referrals.get_or_create_code(self.referrer)
		for doctype in ("CRM Lead", "Customer Referral"):
			frappe.db.delete(
				doctype, {"email": FRIEND["email"]} if doctype == "CRM Lead" else {"referrer": self.referrer}
			)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.local.request = None
		frappe.cache.delete(frappe.cache.make_key(f"rl:{frappe.form_dict.cmd}:{frappe.local.request_ip}"))

	def submit(self, code: str | None = None, **changes):
		referral_api.submit_referral(code or self.code, **{**FRIEND, **changes})

	def count_leads(self) -> int:
		return frappe.db.count("CRM Lead", {"email": FRIEND["email"]})

	def test_the_page_names_only_the_referrers_first_name(self):
		self.assertEqual(referral_signup.get_referrer_first_name(self.code.lower()), "Lindiwe")

	def test_an_unknown_or_invalid_code_gives_no_name(self):
		for code in ("NOBODY999", "bad code!", "", "1' OR 1=1"):
			self.assertIsNone(referral_signup.get_referrer_first_name(code))

	def test_a_valid_code_makes_a_lead_and_a_pending_referral(self):
		self.submit()
		lead = frappe.get_doc("CRM Lead", {"email": FRIEND["email"]})
		self.assertEqual((lead.source, lead.mobile_no), ("Referral", "0825550142"))
		referral = frappe.get_doc("Customer Referral", {"referrer": self.referrer})
		self.assertEqual(
			(referral.crm_lead, referral.status, referral.referred_name),
			(lead.name, "Pending", "Thabo Friend"),
		)
		self.assertEqual(referrals.get_referral(self.referrer)["referrals"][0]["status"], "Pending")
		note = frappe.get_value("FCRM Note", {"reference_docname": lead.name}, "content")
		self.assertIn(self.code, note)
		self.assertIn("12 Acacia Road", note)

	def test_an_invalid_code_still_makes_the_lead_and_the_same_answer_but_no_referral(self):
		self.submit(code="NOBODY999")
		self.assertEqual(self.count_leads(), 1)
		self.assertFalse(frappe.db.exists("Customer Referral", {"referrer": self.referrer}))

	def test_the_same_person_twice_reuses_the_lead_and_the_referral(self):
		self.submit()
		self.submit(phone="0825550142", name="Thabo F")
		self.assertEqual(self.count_leads(), 1)
		self.assertEqual(frappe.db.count("Customer Referral", {"referrer": self.referrer}), 1)

	def test_a_lead_with_the_same_phone_is_matched_without_the_email(self):
		first = frappe.get_doc(
			{
				"doctype": "CRM Lead",
				"first_name": "Old",
				"mobile_no": "0825550142",
				"email": "old-lead@example.com",
			}
		).insert(ignore_permissions=True)
		self.addCleanup(frappe.delete_doc, "CRM Lead", first.name, force=True)
		self.submit()
		self.assertEqual(self.count_leads(), 0)
		self.assertEqual(
			frappe.db.get_value("Customer Referral", {"referrer": self.referrer}, "crm_lead"), first.name
		)

	def test_bad_details_are_refused_and_create_nothing(self):
		for changes in (
			{"phone": "123"},
			{"email": "nope"},
			{"frequency": "Daily"},
			{"name": " "},
			{"suburb": ""},
		):
			with self.subTest(changes=changes), self.assertRaises(referral_signup.InvalidReferralDetails):
				self.submit(**changes)
		self.assertEqual(self.count_leads(), 0)

	def test_the_eleventh_try_from_one_address_is_refused(self):
		for _attempt in range(10):
			self.submit()
		with self.assertRaises(frappe.RateLimitExceededError):
			self.submit()

	def test_the_method_is_public_and_post_only(self):
		self.assertIn(referral_api.submit_referral, frappe.guest_methods)
		self.assertEqual(
			frappe.allowed_http_methods_for_whitelisted_func[referral_api.submit_referral], ["POST"]
		)

	def test_the_share_link_is_the_sites_own_page(self):
		self.assertEqual(
			referrals.get_referral(self.referrer)["url"], f"{frappe.utils.get_url()}/refer/{self.code}"
		)
