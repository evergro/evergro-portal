"""The patches of spec 060 change what the offer shows, never what an existing subscription bills."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, add_months, nowdate

from portal.patches import retire_weed_and_hedge_add_ons, set_package_contents_and_names
from portal.services import (
	offer_catalogue,
	offer_pricing,
	offer_subscription,
	package_update,
	property_quotation,
	visit_tasks,
)
from portal.tests.test_offer_pricing import use_notes_rates
from portal.tests.test_property_quotation import set_drawing
from portal.tests.utils import make_customer_with_login
from portal.tests.visit_utils import make_address, make_plan, make_subscription

WEED = "SRV-PAVE-WEED-ADDON"
LEGACY_PLAN = "_Test Legacy Weed Plan"
ZONE_LINE = "2 Existing Road"


def run_patch_steps() -> None:
	retire_weed_and_hedge_add_ons.execute()
	set_package_contents_and_names.execute()


class TestExistingSubscribersUnchanged(FrappeTestCase):
	def setUp(self):
		use_notes_rates()
		offer_subscription.seed_plans()
		frappe.db.set_value("Item", WEED, "disabled", 0)
		customer = make_customer_with_login("plan-pills-existing@example.com", "Plan Pills Existing")
		address = frappe.db.get_value("Address", {"address_title": customer, "address_line1": ZONE_LINE})
		self.address = address or make_address(customer, ZONE_LINE, "Other")
		set_drawing(self.address, 700, 150, 80)
		self.customer = customer
		make_plan(LEGACY_PLAN, WEED, monthly_cost=60, visits_per_month=1)
		self.legacy = make_subscription(customer, LEGACY_PLAN)

	def make_package_subscription(self, package: str, frequency: str) -> str:
		for name in frappe.get_all("Subscription", {"custom_service_address": self.address}, pluck="name"):
			frappe.delete_doc("Subscription", name, force=True)
		address = frappe.get_doc("Address", self.address)
		lines = property_quotation.get_drawing_lines(address, package, frequency, ["SRV-POOP-SCOOP-ADDON"])
		start = add_days(nowdate(), 60)
		return offer_subscription.make_subscription(self.customer, self.address, lines, start)["subscription"]

	def get_next_invoice(self, name: str) -> list[tuple]:
		subscription = frappe.get_doc("Subscription", name)
		subscription.current_invoice_start = subscription.start_date
		items = subscription.get_items_from_plans(subscription.plans)
		return [(item["item_code"], item["qty"], round(item["rate"], 4)) for item in items]

	def test_the_next_invoice_of_every_kind_of_subscription_is_the_same_after_the_patches(self):
		names = [self.legacy]
		for package, frequency in (("PKG-STANDARD", "Weekly"), ("PKG-PREMIUM", "Fortnightly")):
			names.append(self.make_package_subscription(package, frequency))
			# Only one running plan a property: keep this one, make the next on a copy of the address' plan list
			frappe.db.set_value("Subscription", names[-1], "status", "Cancelled")
		before = {name: self.get_next_invoice(name) for name in names}
		plans_before = {
			name: frappe.get_all("Subscription Plan Detail", {"parent": name}, ["plan", "qty"])
			for name in names
		}
		run_patch_steps()
		run_patch_steps()
		self.assertEqual(before, {name: self.get_next_invoice(name) for name in names})
		self.assertEqual(
			plans_before,
			{
				name: frappe.get_all("Subscription Plan Detail", {"parent": name}, ["plan", "qty"])
				for name in names
			},
		)
		self.assertEqual(frappe.db.get_value("Item", WEED, "disabled"), 0)
		self.assertEqual(before[self.legacy], [(WEED, 1, 60.0)])

	def test_a_disabled_item_cannot_be_invoiced_so_the_retired_add_ons_stay_enabled(self):
		# Found in spec 060: ERPNext refuses "Item is disabled" when the subscription makes its invoice
		package_update.fix_question_effects()
		subscription = frappe.get_doc("Subscription", self.legacy)
		# Today's period, so the invoice falls in an open fiscal year
		subscription.current_invoice_start = nowdate()
		subscription.current_invoice_end = add_months(nowdate(), 1)
		frappe.db.set_single_value("Subscription Settings", "prorate", 0)
		invoice = subscription.create_invoice(nowdate(), subscription.current_invoice_end)
		self.assertEqual([(row.item_code, row.rate) for row in invoice.items], [(WEED, 60.0)])
		frappe.db.set_value("Item", WEED, "disabled", 1)
		with self.assertRaises(frappe.ValidationError):
			subscription.create_invoice(nowdate(), subscription.current_invoice_end)

	def test_a_plan_a_subscription_uses_keeps_its_name(self):
		name = self.make_package_subscription("PKG-STANDARD", "Weekly")
		used = frappe.db.get_value("Subscription Plan Detail", {"parent": name}, "plan")
		package_plan = next(
			row.plan
			for row in frappe.get_doc("Subscription", name).plans
			if offer_subscription.get_plan_interval(row.plan)
		)
		run_patch_steps()
		self.assertTrue(frappe.db.exists("Subscription Plan", used))
		self.assertTrue(frappe.db.exists("Subscription Plan", package_plan))


class TestPatchSteps(FrappeTestCase):
	"""Each step changes a record only while it has the seeded text, and a second run changes nothing."""

	def setUp(self):
		use_notes_rates()

	def test_old_texts_become_the_new_ones_once_and_edits_stay(self):
		frappe.db.set_value("Item", "PKG-STANDARD", "description", offer_catalogue.OLD_STANDARD_DESCRIPTION)
		frappe.db.set_value("Item", "PKG-PREMIUM", "description", "Edited in Desk")
		old_name = package_update.OLD_GREENCARE_NAMES["SVC-GREENCARE-MED"]
		frappe.db.set_value("Item", "SVC-GREENCARE-MED", {"item_name": old_name, "description": old_name})
		frappe.db.set_value("Item", "SRV-POOP-SCOOP-ADDON", "description", "Edited by staff")
		frappe.db.set_value(
			"Item", "SRV-POOL-SKIM-ADDON", "description", "Weekly Pool Surface Skim - Monthly Add-On"
		)
		for _run in range(2):
			run_patch_steps()
		self.assertEqual(
			frappe.db.get_value("Item", "PKG-STANDARD", "description"), offer_catalogue.STANDARD_DESCRIPTION
		)
		self.assertEqual(frappe.db.get_value("Item", "PKG-PREMIUM", "description"), "Edited in Desk")
		self.assertEqual(
			frappe.db.get_value("Item", "SVC-GREENCARE-MED", "item_name"),
			"GreenCare: fertilization and lawn weed control, medium lawn",
		)
		self.assertEqual(
			frappe.db.get_value("Item", "SRV-POOP-SCOOP-ADDON", "description"), "Edited by staff"
		)
		self.assertIn("skim", frappe.db.get_value("Item", "SRV-POOL-SKIM-ADDON", "description"))

	def test_the_bundles_hold_the_new_work_once(self):
		run_patch_steps()
		run_patch_steps()
		for package in ("PKG-STANDARD", "PKG-PREMIUM"):
			children = frappe.get_all("Product Bundle Item", {"parent": package}, pluck="item_code")
			self.assertEqual(children.count(offer_catalogue.HARD_SURFACE_WEEDS), 1)
		self.assertNotIn(
			offer_catalogue.HARD_SURFACE_WEEDS,
			frappe.get_all("Product Bundle Item", {"parent": "PKG-ESSENTIAL"}, pluck="item_code"),
		)

	def test_visit_tasks_say_fertilization_and_weed_control_not_aeration(self):
		frappe.db.delete(visit_tasks.TASK, {"parent": "SVC-GREENCARE-SM"})
		package_update.add_task("SVC-GREENCARE-SM", package_update.OLD_GREENCARE_TASK)
		run_patch_steps()
		run_patch_steps()
		self.assertEqual(visit_tasks.get_item_tasks("SVC-GREENCARE-SM"), [package_update.GREENCARE_TASK])
		premium = visit_tasks.get_item_tasks("PKG-PREMIUM")
		self.assertEqual(premium.count("Hard surface weed control"), 1)
		self.assertIn("Flower bed maintenance", visit_tasks.get_item_tasks("PKG-STANDARD"))

	def test_only_an_unused_package_plan_is_renamed(self):
		new_name = offer_pricing.get_package_plan_name("PKG-ESSENTIAL", "Weekly")
		if frappe.db.exists("Subscription Plan", new_name):
			frappe.delete_doc("Subscription Plan", new_name, force=True)
		make_plan("Essential package, weekly", "PKG-ESSENTIAL", 0, visits_per_month=4)
		frappe.db.set_value(
			"Subscription Plan", "Essential package, weekly", "price_determination", "Based On Price List"
		)
		package_update.rename_unused_plans()
		self.assertTrue(frappe.db.exists("Subscription Plan", new_name))
		self.assertFalse(frappe.db.exists("Subscription Plan", "Essential package, weekly"))
		package_update.rename_unused_plans()
		self.assertTrue(frappe.db.exists("Subscription Plan", new_name))

	def test_an_answer_that_added_a_retired_add_on_changes_its_effect(self):
		from portal.tests.test_offer_flow import make_campaign, make_question

		campaign = make_campaign(
			"retire-effects",
			custom_questions=[
				make_question(
					"bother",
					"paveweeds",
					"Add add-on",
					WEED,
					answer_reply="We can treat those every month.",
					reason="Weeds come through your paving, so we added monthly pavement weed control.",
				),
				make_question("hedge", "yes", "Add add-on", "SVC-EDGE"),
			],
		)
		campaign.append(
			"custom_questions",
			make_question(
				"goal",
				"green",
				"Suggest package",
				"PKG-PREMIUM",
				reason="Edited. Premium feeds and aerates it.",
			),
		)
		campaign.save(ignore_permissions=True)
		for _run in range(2):
			package_update.fix_question_effects()
			package_update.fix_question_wording()
		rows = {row.question_key: row for row in frappe.get_doc("Campaign", campaign.name).custom_questions}
		self.assertEqual(
			(rows["bother"].effect, rows["bother"].effect_value), ("Suggest package", "PKG-STANDARD")
		)
		self.assertEqual(rows["bother"].reason, package_update.NEW_PAVE_ANSWER["reason"])
		self.assertEqual((rows["hedge"].effect, rows["hedge"].effect_value), ("Nothing", ""))
		self.assertEqual(rows["goal"].reason, "Edited. Premium feeds it and controls the weeds.")
