"""The walk-through seed clears the known dev faults (spec 040 Phase 0)."""

import frappe
from frappe.tests.utils import FrappeTestCase

from portal.services import offer_catalogue, offer_pricing
from portal.tests import walkthrough_seed

LEFTOVERS = {
	"SVC-POOP": "Poop scoop (dog waste)",
	"SVC-POOL": "Pool care",
	"SVC-CLEANUP": "Once-off clean-up",
}


class TestWalkthroughSeed(FrappeTestCase):
	def setUp(self):
		offer_catalogue.seed()
		for code, name in LEFTOVERS.items():
			if not frappe.db.exists("Item", code):
				offer_catalogue.make_item(code, name, "Nos", offer_pricing.ADD_ON_GROUP)
			frappe.db.set_value("Item", code, "disabled", 0)

	def test_the_leftover_add_ons_leave_the_offer(self):
		self.assertTrue(set(LEFTOVERS) <= {row["id"] for row in offer_pricing.get_add_ons()})
		walkthrough_seed.disable_leftover_offer_items()
		ids = [row["id"] for row in offer_pricing.get_add_ons()]
		self.assertFalse(set(LEFTOVERS) & set(ids))
		self.assertIn("SRV-POOP-SCOOP-ADDON", ids)

	def test_leftovers_are_disabled_not_deleted(self):
		walkthrough_seed.disable_leftover_offer_items()
		for code in LEFTOVERS:
			self.assertEqual(frappe.db.get_value("Item", code, "disabled"), 1)

	def test_a_second_run_changes_nothing(self):
		walkthrough_seed.seed()
		self.assertEqual(walkthrough_seed.disable_leftover_offer_items(), [])
		roles = frappe.get_roles(walkthrough_seed.STAFF_EMAIL)
		self.assertTrue(set(walkthrough_seed.STAFF_ROLES) <= set(roles))
		walkthrough_seed.seed()
		self.assertEqual(frappe.db.count("User", {"name": walkthrough_seed.STAFF_EMAIL}), 1)

	def test_a_session_is_only_made_for_walk_through_users(self):
		with self.assertRaises(frappe.ValidationError):
			walkthrough_seed.start_session("Administrator")
		user = walkthrough_seed.make_staff_user()
		try:
			sid = walkthrough_seed.start_session(user)
		finally:
			frappe.set_user("Administrator")
		self.assertEqual(get_session_user(sid), user)
		walkthrough_seed.end_sessions(user)
		self.assertIsNone(get_session_user(sid))


def get_session_user(sid: str) -> str | None:
	rows = frappe.db.sql("select user from tabSessions where sid = %s", sid)
	return rows[0][0] if rows else None
